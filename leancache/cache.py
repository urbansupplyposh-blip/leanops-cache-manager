"""
Core caching layer using SQLite for exact-match caching
"""

import sqlite3
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path


class CacheManager:
    """SQLite-based cache for LLM API calls"""
    
    def __init__(self, cache_dir=None):
        """
        Initialize cache manager
        
        Args:
            cache_dir: Directory for cache DB (default: ~/.openclaw/cache/)
        """
        if cache_dir is None:
            cache_dir = Path.home() / ".openclaw" / "cache"
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.db_path = self.cache_dir / "leancache.db"
        self._init_db()
        
        # Stats for current session
        self.session_hits = 0
        self.session_misses = 0
        self.session_saved = 0.0
    
    def _init_db(self):
        """Initialize SQLite database with cache table"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache_entries (
                    hash TEXT PRIMARY KEY,
                    model TEXT NOT NULL,
                    prompt_hash TEXT NOT NULL,
                    prompt_preview TEXT,
                    response TEXT NOT NULL,
                    tokens_used INTEGER,
                    cost REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_hit TIMESTAMP,
                    hit_count INTEGER DEFAULT 0
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cost_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    model TEXT NOT NULL,
                    tokens_in INTEGER,
                    tokens_out INTEGER,
                    cost REAL,
                    cached BOOLEAN DEFAULT FALSE,
                    agent_name TEXT
                )
            """)
            
            conn.commit()
    
    def _generate_hash(self, model, prompt, **kwargs):
        """Generate hash for cache key"""
        # Normalize: sort kwargs for consistent hashing
        key_data = {
            "model": model,
            "prompt": prompt,
            "params": {k: v for k, v in sorted(kwargs.items()) if v is not None}
        }
        key_string = json.dumps(key_data, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(key_string.encode()).hexdigest()
    
    def get(self, model, prompt, **kwargs):
        """
        Check cache for existing response
        
        Returns:
            tuple: (response_dict, cost_saved) or (None, 0)
        """
        cache_key = self._generate_hash(model, prompt, **kwargs)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT response, cost, hit_count FROM cache_entries WHERE hash = ?",
                (cache_key,)
            )
            row = cursor.fetchone()
            
            if row:
                # Cache hit
                response_json, cost, hit_count = row
                
                # Update hit stats
                conn.execute(
                    """UPDATE cache_entries 
                       SET hit_count = ?, last_hit = CURRENT_TIMESTAMP 
                       WHERE hash = ?""",
                    (hit_count + 1, cache_key)
                )
                conn.commit()
                
                self.session_hits += 1
                
                return json.loads(response_json), cost
        
        self.session_misses += 1
        return None, 0
    
    def set(self, model, prompt, response, tokens_used=0, cost=0.0, **kwargs):
        """
        Store response in cache
        
        Args:
            model: Model ID used
            prompt: Original prompt
            response: Response data (will be JSON serialized)
            tokens_used: Number of tokens consumed
            cost: Cost of the API call
        """
        cache_key = self._generate_hash(model, prompt, **kwargs)
        prompt_preview = prompt[:200] + "..." if len(prompt) > 200 else prompt
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT OR REPLACE INTO cache_entries 
                   (hash, model, prompt_hash, prompt_preview, response, tokens_used, cost, last_hit, hit_count)
                   VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, 0)""",
                (cache_key, model, cache_key[:16], prompt_preview, 
                 json.dumps(response), tokens_used, cost)
            )
            conn.commit()
    
    def log_call(self, model, tokens_in, tokens_out, cost, cached=False, agent_name=None):
        """Log API call to cost tracker"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO cost_log 
                   (model, tokens_in, tokens_out, cost, cached, agent_name)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (model, tokens_in, tokens_out, cost, cached, agent_name)
            )
            conn.commit()
    
    def get_stats(self, days=1):
        """Get cache statistics for last N days"""
        with sqlite3.connect(self.db_path) as conn:
            # Cache stats
            cursor = conn.execute(
                """SELECT 
                    COUNT(*) as total_entries,
                    SUM(hit_count) as total_hits,
                    AVG(hit_count) as avg_hits
                   FROM cache_entries
                   WHERE created_at >= datetime('now', '-{} days')""".format(days)
            )
            cache_stats = cursor.fetchone()
            
            # Cost stats
            cursor = conn.execute(
                """SELECT 
                    COUNT(*) as total_calls,
                    SUM(CASE WHEN cached = 1 THEN 1 ELSE 0 END) as cache_hits,
                    SUM(cost) as total_cost,
                    SUM(CASE WHEN cached = 1 THEN cost ELSE 0 END) as saved_cost,
                    model
                   FROM cost_log
                   WHERE timestamp >= datetime('now', '-{} days')
                   GROUP BY model""".format(days)
            )
            cost_stats = cursor.fetchall()
            
            return {
                "cache_entries": cache_stats[0] or 0,
                "total_hits": cache_stats[1] or 0,
                "avg_hits_per_entry": round(cache_stats[2] or 0, 2),
                "cost_by_model": cost_stats
            }
    
    def clear(self, older_than_days=None):
        """Clear cache entries"""
        with sqlite3.connect(self.db_path) as conn:
            if older_than_days:
                conn.execute(
                    "DELETE FROM cache_entries WHERE created_at < datetime('now', '-{} days')".format(older_than_days)
                )
            else:
                conn.execute("DELETE FROM cache_entries")
            conn.commit()
    
    def session_summary(self):
        """Get summary of current session"""
        total = self.session_hits + self.session_misses
        hit_rate = (self.session_hits / total * 100) if total > 0 else 0
        
        return {
            "hits": self.session_hits,
            "misses": self.session_misses,
            "total": total,
            "hit_rate": round(hit_rate, 1)
        }

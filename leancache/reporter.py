"""
CLI reporting for cache and cost stats
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path


def generate_report(cache_db_path, days=1):
    """
    Generate daily cache and cost report
    
    Args:
        cache_db_path: Path to cache SQLite database
        days: Number of days to report on
        
    Returns:
        str: Formatted report
    """
    if not Path(cache_db_path).exists():
        return "No cache data found. Run some cached calls first."
    
    conn = sqlite3.connect(cache_db_path)
    
    # Get today's date range
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Cache stats
    cursor = conn.execute("""
        SELECT 
            COUNT(*) as total_entries,
            COALESCE(SUM(hit_count), 0) as total_hits
        FROM cache_entries
        WHERE DATE(created_at) >= DATE('now', '-{} days')
    """.format(days))
    
    cache_result = cursor.fetchone()
    total_entries = cache_result[0] or 0
    total_hits = cache_result[1] or 0
    
    # Cost stats by model
    cursor = conn.execute("""
        SELECT 
            model,
            COUNT(*) as calls,
            SUM(CASE WHEN cached = 1 THEN 1 ELSE 0 END) as hits,
            SUM(CASE WHEN cached = 0 THEN 1 ELSE 0 END) as misses,
            SUM(cost) as total_cost,
            SUM(CASE WHEN cached = 1 THEN cost ELSE 0 END) as saved_cost
        FROM cost_log
        WHERE DATE(timestamp) >= DATE('now', '-{} days')
        GROUP BY model
        ORDER BY total_cost DESC
    """.format(days))
    
    cost_by_model = cursor.fetchall()
    
    # Calculate totals
    total_calls = sum(row[1] for row in cost_by_model)
    total_hits_cost = sum(row[2] for row in cost_by_model)
    total_misses = sum(row[3] for row in cost_by_model)
    total_cost = sum(row[4] for row in cost_by_model)
    total_saved = sum(row[5] for row in cost_by_model)
    
    # What it would have cost without cache
    cost_without_cache = total_cost + total_saved
    
    # Calculate percentages
    hit_rate = (total_hits_cost / total_calls * 100) if total_calls > 0 else 0
    savings_pct = (total_saved / cost_without_cache * 100) if cost_without_cache > 0 else 0
    
    # Build report
    lines = [
        "",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "📊 LeanOps Cache Manager Report",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "",
        f"Period: Last {days} day(s)",
        "",
        "API CALLS:",
        f"  Total:        {total_calls}",
        f"  Cache Hits:   {total_hits_cost} ({hit_rate:.1f}%)",
        f"  Cache Misses: {total_misses}",
        "",
        "CACHE STATS:",
        f"  Active Entries: {total_entries}",
        f"  Total Hits:     {total_hits}",
        "",
        "COST BREAKDOWN:",
    ]
    
    for model, calls, hits, misses, cost, saved in cost_by_model:
        lines.append(f"  {model[:30]:<30}")
        lines.append(f"    Calls: {calls:>3} | Hits: {hits:>3} | Cost: ${cost:.4f}")
    
    lines.extend([
        "",
        "💰 SAVINGS:",
        f"  Without cache: ${cost_without_cache:.4f}",
        f"  With cache:    ${total_cost:.4f}",
        f"  Saved:         ${total_saved:.4f} ({savings_pct:.1f}%)",
        "",
        "Status: ✅ Active, monitoring all agents",
        "",
        f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    ])
    
    conn.close()
    return "\n".join(lines)


def print_report(cache_db_path, days=1):
    """Print report to console"""
    print(generate_report(cache_db_path, days))


if __name__ == "__main__":
    import sys
    
    db_path = sys.argv[1] if len(sys.argv) > 1 else "~/.openclaw/cache/leancache.db"
    db_path = Path(db_path).expanduser()
    
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    
    print_report(db_path, days)

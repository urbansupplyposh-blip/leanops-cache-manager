#!/usr/bin/env python3
"""
Demo script showing LeanCache functionality
"""

import os
import sys

# Add leancache to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from leancache import CacheManager
from leancache.tracker import CostTracker


def demo_cache():
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("🧪 LeanCache Demo")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
    
    # Initialize cache
    cache = CacheManager()
    print("✅ Cache initialized")
    print(f"   Database: {cache.db_path}\n")
    
    # Simulate some cached calls
    print("Simulating API calls...\n")
    
    test_prompts = [
        ("openai/gpt-5.2-codex", "Write a Python function to calculate fibonacci"),
        ("ollama/kimi-k2.5:cloud", "Summarize this text"),
        ("openai/gpt-4o", "Explain docker containers"),
    ]
    
    for model, prompt in test_prompts:
        cost = CostTracker.calculate_cost(model, 150, 300)
        
        # Simulate storing
        mock_response = {
            "content": f"Response for: {prompt[:30]}...",
            "model": model
        }
        cache.set(model, prompt, mock_response, tokens_used=450, cost=cost)
        print(f"Cached: {model.split('/')[-1][:20]:<20} | ${cost:.5f}")
    
    # Simulate cache hits
    print("\nSimulating cache hits...\n")
    for model, prompt in test_prompts[:2]:  # Hit first two
        response, saved = cache.get(model, prompt)
        if response:
            cache.log_call(model, 150, 300, saved, cached=True, agent_name="demo")
            print(f"Hit:   {model.split('/')[-1][:20]:<20} | Saved: ${saved:.5f}")
    
    # Show session stats
    print("\n📊 Session Stats:")
    stats = cache.session_summary()
    print(f"   Hits: {stats['hits']}")
    print(f"   Misses: {stats['misses']}")
    print(f"   Hit Rate: {stats['hit_rate']:.1f}%")
    
    # Show full report
    print("\n" + "━" * 50)
    print("\n📈 Full Report:\n")
    
    from leancache.reporter import generate_report
    report = generate_report(cache.db_path, days=1)
    print(report)


if __name__ == "__main__":
    demo_cache()

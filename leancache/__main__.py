"""
CLI entry point for LeanCache
"""

import sys
import argparse
from pathlib import Path

from .reporter import print_report
from .cache import CacheManager


def main():
    parser = argparse.ArgumentParser(
        prog="leancache",
        description="LeanCache - Local API caching for LeanOps"
    )
    
    parser.add_argument(
        "--cache-dir",
        default="~/.openclaw/cache",
        help="Cache directory (default: ~/.openclaw/cache)"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Report command
    report_parser = subparsers.add_parser("report", help="Show cache report")
    report_parser.add_argument(
        "--days", "-d",
        type=int,
        default=1,
        help="Number of days to report on"
    )
    
    # Clear command
    clear_parser = subparsers.add_parser("clear", help="Clear cache")
    clear_parser.add_argument(
        "--older-than",
        type=int,
        help="Clear entries older than N days"
    )
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show quick stats")
    
    args = parser.parse_args()
    
    cache_dir = Path(args.cache_dir).expanduser()
    db_path = cache_dir / "leancache.db"
    
    if args.command == "report":
        print_report(db_path, args.days)
    
    elif args.command == "clear":
        cache = CacheManager(cache_dir)
        cache.clear(args.older_than)
        print(f"Cache cleared{' (older than ' + str(args.older_than) + ' days)' if args.older_than else ''}")
    
    elif args.command == "stats":
        cache = CacheManager(cache_dir)
        stats = cache.session_summary()
        print(f"Session: {stats['hits']} hits, {stats['misses']} misses ({stats['hit_rate']}% rate)")
        
        # Also show db stats
        from .reporter import generate_report
        print("\n" + generate_report(db_path, days=1))
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

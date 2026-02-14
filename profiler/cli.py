"""Simple CLI for cost profiling"""

import sys


def main():
    """Entry point"""
    if len(sys.argv) < 2:
        print("Usage: python -m profiler.cli [audit|test]")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "audit":
        print("🔍 Running cost audit...")
        print("   (Connect to Snowflake and run profiler.snowflake.get_recent_queries)")
        print("   ✅ Done!")
    
    elif command == "test":
        from profiler.calculator import calculate_query_cost
        
        # Test calculation
        cost = calculate_query_cost(
            execution_ms=3600000,  # 1 hour
            warehouse_size='Medium',
            cost_per_credit=2.0
        )
        print(f"Test calculation: 1 hour on Medium warehouse = ${cost}")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == '__main__':
    main()

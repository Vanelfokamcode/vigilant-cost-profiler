"""CLI for Vigilant Cost Profiler"""

import sys
import os
from dotenv import load_dotenv

load_dotenv()


def sync_from_snowflake(days: int = 7):
    """Sync data from Snowflake to local cache"""
    from profiler.connection import get_snowflake_connection
    from profiler.snowflake import get_query_history, get_warehouse_metering
    from profiler.cache import CostCache
    
    print(f"🔄 Syncing last {days} days from Snowflake...")
    
    try:
        # Connect to Snowflake
        conn = get_snowflake_connection()
        
        # Fetch data
        print("  📊 Fetching query history...")
        queries = get_query_history(conn, days=days)
        print(f"    Found {len(queries)} queries")
        
        print("  💳 Fetching warehouse metering...")
        metering = get_warehouse_metering(conn, days=days)
        print(f"    Found {len(metering)} metering records")
        
        conn.close()
        
        # Cache locally
        cache = CostCache()
        cache.insert_queries(queries)
        cache.insert_metering(metering)
        cache.close()
        
        print("✅ Sync complete!")
        
    except Exception as e:
        print(f"❌ Snowflake sync failed: {e}")
        print("\n💡 TIP: Run 'python -m profiler.cli demo' to generate synthetic data")


def generate_demo_data():
    """Generate synthetic data for demo"""
    from profiler.synthetic import save_synthetic_data
    save_synthetic_data()


def show_summary():
    """Show cost summary from cache"""
    from profiler.cache import CostCache
    from profiler.calculator import WAREHOUSE_CREDITS
    
    cache = CostCache()
    summary = cache.get_cost_summary()
    
    if not summary:
        print("❌ No data in cache.")
        print("\nOptions:")
        print("  1. Run 'python -m profiler.cli demo' for synthetic data")
        print("  2. Run 'python -m profiler.cli sync' to fetch from Snowflake")
        return
    
    cost_per_credit = float(os.getenv('COST_PER_CREDIT', 2.0))
    
    print("\n" + "="*90)
    print("📊 VIGILANT COST PROFILER - SUMMARY")
    print("="*90)
    
    # Calculate totals
    total_queries = sum(r['executions'] for r in summary)
    total_time_ms = sum(r['total_ms'] for r in summary)
    
    print(f"\n📈 Overview:")
    print(f"  Total Queries: {total_queries:,}")
    print(f"  Total Runtime: {total_time_ms/1000/3600:.2f} hours")
    print(f"  Unique Models: {len(summary)}")
    
    print(f"\n💰 Top Models by Cost:\n")
    print(f"{'Model':<35} {'Env':<8} {'Runs':<8} {'Avg Time':<12} {'Total Time':<12} {'Est. Cost':<12}")
    print("-" * 95)
    
    for row in summary[:15]:  # Top 15
        model = (row['dbt_model'] or 'unknown')[:34]
        env = (row['dbt_env'] or 'unk')[:7]
        runs = row['executions']
        avg_ms = row['avg_ms']
        total_ms = row['total_ms']
        
        # Rough cost estimate (would need actual warehouse size per query)
        # Assuming Medium warehouse average (4 credits/hour)
        total_hours = total_ms / 1000 / 3600
        estimated_cost = total_hours * 4 * cost_per_credit  # 4 = Medium warehouse
        
        avg_time = f"{avg_ms/1000:.1f}s"
        total_time = f"{total_ms/1000:.1f}s"
        cost = f"${estimated_cost:.2f}"
        
        print(f"{model:<35} {env:<8} {runs:<8} {avg_time:<12} {total_time:<12} {cost:<12}")
    
    print("\n" + "="*90)
    
    # Environment breakdown
    env_summary = cache.conn.execute("""
        SELECT
            dbt_env,
            COUNT(*) as queries,
            SUM(total_elapsed_ms) as total_ms
        FROM query_history
        WHERE is_dbt = true
        GROUP BY dbt_env
        ORDER BY total_ms DESC
    """).fetchdf()
    
    if not env_summary.empty:
        print("\n🌍 By Environment:\n")
        for _, row in env_summary.iterrows():
            env = row['dbt_env'] or 'unknown'
            queries = row['queries']
            hours = row['total_ms'] / 1000 / 3600
            cost = hours * 4 * cost_per_credit
            print(f"  {env:<10} {queries:>6} queries  |  {hours:>8.2f} hours  |  ${cost:>8.2f}")
    
    cache.close()


def show_waste():
    """Identify wasteful queries"""
    from profiler.cache import CostCache
    
    cache = CostCache()
    
    # Find queries with bad scan-to-return ratio
    wasteful = cache.conn.execute("""
        SELECT
            dbt_model,
            dbt_env,
            COUNT(*) as occurrences,
            AVG(bytes_scanned) as avg_bytes_scanned,
            AVG(rows_produced) as avg_rows_produced,
            AVG(bytes_scanned / NULLIF(rows_produced, 0)) as bytes_per_row
        FROM query_history
        WHERE is_dbt = true
            AND rows_produced > 0
        GROUP BY dbt_model, dbt_env
        HAVING bytes_per_row > 1000000  -- More than 1MB per row = wasteful
        ORDER BY bytes_per_row DESC
        LIMIT 10
    """).fetchdf()
    
    if wasteful.empty:
        print("✅ No obviously wasteful queries detected!")
        cache.close()
        return
    
    print("\n⚠️  POTENTIALLY WASTEFUL QUERIES\n")
    print("(High bytes scanned relative to rows returned)\n")
    print(f"{'Model':<30} {'Env':<8} {'Occurs':<8} {'Bytes/Row':<15} {'Status':<20}")
    print("-" * 85)
    
    for _, row in wasteful.iterrows():
        model = (row['dbt_model'] or 'unknown')[:29]
        env = (row['dbt_env'] or 'unk')[:7]
        occurs = int(row['occurrences'])
        bytes_per_row = row['bytes_per_row']
        
        if bytes_per_row > 10_000_000:
            status = "🔴 VERY WASTEFUL"
        elif bytes_per_row > 5_000_000:
            status = "🟡 WASTEFUL"
        else:
            status = "🟢 Monitor"
        
        print(f"{model:<30} {env:<8} {occurs:<8} {bytes_per_row/1_000_000:>10.1f} MB    {status:<20}")
    
    print("\n💡 Recommendations:")
    print("  • Check if these models need better partitioning")
    print("  • Consider adding WHERE clauses to filter earlier")
    print("  • Review if all columns are necessary")
    
    cache.close()


def main():
    """CLI entry point"""
    if len(sys.argv) < 2:
        print("""
╔══════════════════════════════════════════════════════════════╗
║         VIGILANT COST PROFILER - CLI                         ║
╚══════════════════════════════════════════════════════════════╝

Commands:
  demo           Generate synthetic data for testing (no Snowflake needed)
  test           Test Snowflake connection
  sync [days]    Sync data from Snowflake (default: 7 days)
  summary        Show cost summary by model
  waste          Identify wasteful queries
  
Examples:
  python -m profiler.cli demo         # Start here if no Snowflake
  python -m profiler.cli summary      # View costs
  python -m profiler.cli waste        # Find inefficient queries
  python -m profiler.cli sync 30      # Sync 30 days from Snowflake
        """)
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == "demo":
        generate_demo_data()
        print("\n✅ Demo data ready! Now run:")
        print("  python -m profiler.cli summary")
    
    elif command == "test":
        from profiler.connection import test_connection
        test_connection()
    
    elif command == "sync":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
        sync_from_snowflake(days)
    
    elif command == "summary":
        show_summary()
    
    elif command == "waste":
        show_waste()
    
    else:
        print(f"❌ Unknown command: {command}")
        print("Run 'python -m profiler.cli' for help")
        sys.exit(1)


if __name__ == '__main__':
    main()

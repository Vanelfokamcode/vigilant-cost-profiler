"""Generate synthetic Snowflake data for demo purposes"""

import random
import json
from datetime import datetime, timedelta
from typing import List, Dict


# Realistic dbt model names
DBT_MODELS = [
    'stg_orders', 'stg_customers', 'stg_products', 'stg_payments',
    'int_order_items', 'int_customer_orders', 'int_revenue_daily',
    'fct_orders', 'fct_revenue', 'fct_customer_lifetime_value',
    'dim_customers', 'dim_products', 'dim_dates',
    'rpt_sales_dashboard', 'rpt_executive_summary'
]

# Realistic warehouse sizes
WAREHOUSE_SIZES = ['X-Small', 'Small', 'Medium', 'Large', 'X-Large']

# Environments
ENVIRONMENTS = ['prod', 'dev', 'staging']

# Cost centers
COST_CENTERS = ['analytics', 'data_engineering', 'marketing', 'finance']

# Users
USERS = ['alice', 'bob', 'charlie', 'data_team', 'dbt_cloud']


def generate_query_text(model: str, env: str, cost_center: str) -> str:
    """Generate realistic SQL with embedded metadata"""
    
    metadata = {
        'dbt_model': model,
        'dbt_env': env,
        'cost_center': cost_center,
        'project': 'vigilant-cost-profiler'
    }
    
    # Random SQL operation
    operations = [
        f"SELECT * FROM analytics.{model} WHERE created_at >= CURRENT_DATE - 7",
        f"INSERT INTO analytics.{model} SELECT * FROM staging.raw_{model}",
        f"CREATE OR REPLACE TABLE analytics.{model} AS SELECT ...",
        f"MERGE INTO analytics.{model} USING staging.updates ...",
    ]
    
    sql = random.choice(operations)
    
    return f"/* {json.dumps(metadata)} */\n{sql}"


def generate_query_history(days: int = 7, queries_per_day: int = 100) -> List[Dict]:
    """
    Generate synthetic query history
    
    Args:
        days: Number of days of history
        queries_per_day: Approximate queries per day
        
    Returns:
        List of query metadata dicts (same format as Snowflake)
    """
    queries = []
    
    for day in range(days):
        date = datetime.now() - timedelta(days=day)
        
        for _ in range(queries_per_day):
            # Random timing during the day
            hour = random.randint(0, 23)
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            
            start_time = date.replace(hour=hour, minute=minute, second=second)
            
            # Random execution time (most queries are fast, some are slow)
            if random.random() < 0.8:
                # 80% of queries: fast (under 10 seconds)
                execution_ms = random.randint(100, 10000)
            else:
                # 20% of queries: slow (10s to 5 minutes)
                execution_ms = random.randint(10000, 300000)
            
            end_time = start_time + timedelta(milliseconds=execution_ms)
            
            # Random model, env, etc.
            model = random.choice(DBT_MODELS)
            env = random.choice(ENVIRONMENTS)
            cost_center = random.choice(COST_CENTERS)
            user = random.choice(USERS)
            warehouse_size = random.choice(WAREHOUSE_SIZES)
            
            # Generate query text with metadata
            query_text = generate_query_text(model, env, cost_center)
            
            # Bytes scanned (correlated with execution time)
            # Slow queries tend to scan more data
            bytes_scanned = execution_ms * random.randint(1000, 100000)
            
            # Rows produced
            rows_produced = random.randint(10, 1000000)
            
            query = {
                'query_id': f"01b{random.randint(10000000, 99999999)}-{random.randint(1000, 9999)}",
                'query_text': query_text,
                'user_name': user,
                'role_name': 'TRANSFORMER' if env == 'prod' else 'DEVELOPER',
                'warehouse_name': f"{env.upper()}_WH",
                'warehouse_size': warehouse_size,
                'execution_status': 'SUCCESS',
                'error_message': None,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'total_elapsed_ms': execution_ms,
                'bytes_scanned': bytes_scanned,
                'rows_produced': rows_produced,
                'compilation_ms': random.randint(10, 500),
                'execution_ms': execution_ms - random.randint(10, 500),
                'queued_ms': random.randint(0, 1000),
                'dbt_model': model,
                'dbt_env': env,
                'cost_center': cost_center,
                'is_dbt': True
            }
            
            queries.append(query)
    
    return queries


def generate_warehouse_metering(days: int = 7) -> List[Dict]:
    """Generate synthetic warehouse metering data"""
    
    metering = []
    
    warehouses = ['PROD_WH', 'DEV_WH', 'STAGING_WH']
    
    for day in range(days):
        date = datetime.now() - timedelta(days=day)
        
        # Each warehouse, every hour
        for hour in range(24):
            start_time = date.replace(hour=hour, minute=0, second=0)
            end_time = start_time + timedelta(hours=1)
            
            for warehouse in warehouses:
                # Production uses more credits
                if warehouse == 'PROD_WH':
                    credits_used = random.uniform(0.5, 4.0)
                elif warehouse == 'DEV_WH':
                    credits_used = random.uniform(0.1, 1.5)
                else:
                    credits_used = random.uniform(0.05, 0.8)
                
                # Cloud services is usually 10% of compute
                credits_compute = credits_used * 0.9
                credits_cloud = credits_used * 0.1
                
                metering.append({
                    'start_time': start_time.isoformat(),
                    'end_time': end_time.isoformat(),
                    'warehouse_name': warehouse,
                    'credits_used': round(credits_used, 4),
                    'credits_compute': round(credits_compute, 4),
                    'credits_cloud_services': round(credits_cloud, 4)
                })
    
    return metering


def generate_storage_usage(days: int = 30) -> List[Dict]:
    """Generate synthetic storage usage data"""
    
    storage = []
    databases = ['PROD_DB', 'DEV_DB', 'STAGING_DB', 'ANALYTICS_DB']
    
    for day in range(days):
        date = datetime.now() - timedelta(days=day)
        
        for db in databases:
            # Storage grows over time
            base_storage = {
                'PROD_DB': 5 * (1024**4),      # 5 TB
                'DEV_DB': 500 * (1024**3),     # 500 GB
                'STAGING_DB': 200 * (1024**3), # 200 GB
                'ANALYTICS_DB': 2 * (1024**4)  # 2 TB
            }
            
            # Add some random variation
            storage_bytes = base_storage[db] * random.uniform(0.95, 1.05)
            failsafe_bytes = storage_bytes * random.uniform(0.05, 0.15)
            
            storage.append({
                'usage_date': date.date().isoformat(),
                'database_name': db,
                'database_bytes': int(storage_bytes),
                'failsafe_bytes': int(failsafe_bytes),
                'database_tb': round(storage_bytes / (1024**4), 4),
                'failsafe_tb': round(failsafe_bytes / (1024**4), 4)
            })
    
    return storage


def save_synthetic_data():
    """Generate and save all synthetic data to cache"""
    from profiler.cache import CostCache
    
    print("🎲 Generating synthetic data...")
    
    # Generate data
    queries = generate_query_history(days=7, queries_per_day=150)
    metering = generate_warehouse_metering(days=7)
    storage = generate_storage_usage(days=30)
    
    print(f"  Generated {len(queries)} queries")
    print(f"  Generated {len(metering)} metering records")
    print(f"  Generated {len(storage)} storage records")
    
    # Save to cache
    cache = CostCache()
    cache.insert_queries(queries)
    cache.insert_metering(metering)
    # cache.insert_storage(storage)  # TODO: add this method
    cache.close()
    
    print("✅ Synthetic data saved to cache!")
    print("\nNow run: python -m profiler.cli summary")

"""Local cache using DuckDB"""

import duckdb
from typing import List, Dict
from pathlib import Path


class CostCache:
    """Local cache for Snowflake query data"""
    
    def __init__(self, db_path: str = "vigilant_cache.db"):
        """Initialize DuckDB connection"""
        self.db_path = db_path
        self.conn = duckdb.connect(db_path)
        self._init_tables()
    
    def _init_tables(self):
        """Create cache tables if they don't exist"""
        
        # Query history table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS query_history (
                query_id VARCHAR PRIMARY KEY,
                query_text VARCHAR,
                user_name VARCHAR,
                role_name VARCHAR,
                warehouse_name VARCHAR,
                warehouse_size VARCHAR,
                execution_status VARCHAR,
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                total_elapsed_ms INTEGER,
                bytes_scanned BIGINT,
                rows_produced BIGINT,
                compilation_ms INTEGER,
                execution_ms INTEGER,
                queued_ms INTEGER,
                dbt_model VARCHAR,
                dbt_env VARCHAR,
                cost_center VARCHAR,
                is_dbt BOOLEAN,
                cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Warehouse metering table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS warehouse_metering (
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                warehouse_name VARCHAR,
                credits_used DOUBLE,
                credits_compute DOUBLE,
                credits_cloud_services DOUBLE,
                cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (start_time, warehouse_name)
            )
        """)
    
    def insert_queries(self, queries: List[Dict]):
        """Insert query history into cache"""
        if not queries:
            return
        
        # Convert to DuckDB-friendly format
        self.conn.executemany("""
            INSERT OR REPLACE INTO query_history 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, [
            (
                q['query_id'],
                q['query_text'],
                q['user_name'],
                q['role_name'],
                q['warehouse_name'],
                q['warehouse_size'],
                q['execution_status'],
                q['start_time'],
                q['end_time'],
                q['total_elapsed_ms'],
                q['bytes_scanned'],
                q['rows_produced'],
                q['compilation_ms'],
                q['execution_ms'],
                q['queued_ms'],
                q['dbt_model'],
                q['dbt_env'],
                q['cost_center'],
                q['is_dbt']
            )
            for q in queries
        ])
        
        print(f"✅ Cached {len(queries)} queries")
    
    def insert_metering(self, metrics: List[Dict]):
        """Insert warehouse metering into cache"""
        if not metrics:
            return
        
        self.conn.executemany("""
            INSERT OR REPLACE INTO warehouse_metering 
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, [
            (
                m['start_time'],
                m['end_time'],
                m['warehouse_name'],
                m['credits_used'],
                m['credits_compute'],
                m['credits_cloud_services']
            )
            for m in metrics
        ])
        
        print(f"✅ Cached {len(metrics)} metering records")
    
    def get_dbt_queries(self, days: int = 7) -> List[Dict]:
        """Query cached dbt queries"""
        result = self.conn.execute(f"""
            SELECT *
            FROM query_history
            WHERE is_dbt = true
                AND start_time >= CURRENT_TIMESTAMP - INTERVAL '{days} days'
            ORDER BY start_time DESC
        """).fetchdf()
        
        return result.to_dict('records')
    
    def get_cost_summary(self) -> List[Dict]:
        """Get cost summary from cache"""
        result = self.conn.execute("""
            SELECT
                dbt_model,
                dbt_env,
                cost_center,
                COUNT(*) as executions,
                SUM(total_elapsed_ms) as total_ms,
                AVG(total_elapsed_ms) as avg_ms,
                SUM(bytes_scanned) as total_bytes
            FROM query_history
            WHERE is_dbt = true
            GROUP BY dbt_model, dbt_env, cost_center
            ORDER BY total_ms DESC
        """).fetchdf()
        
        return result.to_dict('records')
    
    def close(self):
        """Close DuckDB connection"""
        self.conn.close()

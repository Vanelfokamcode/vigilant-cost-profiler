"""Extract cost data from Snowflake QUERY_HISTORY"""

import json
import re
from datetime import datetime, timedelta


def extract_tag(query_text):
    """Extract cost tag from SQL comment"""
    pattern = r'/\*\s*({.*?})\s*\*/'
    match = re.search(pattern, query_text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except:
            return None
    return None


def get_recent_queries(connection, days=7):
    """
    Fetch queries from Snowflake
    
    Args:
        connection: Snowflake connection object
        days: Number of days to look back
        
    Returns:
        List of dicts with query metadata
    """
    query = f"""
    SELECT
        query_id,
        query_text,
        user_name,
        warehouse_size,
        total_elapsed_time,
        bytes_scanned,
        start_time
    FROM snowflake.account_usage.query_history
    WHERE start_time >= DATEADD(day, -{days}, CURRENT_TIMESTAMP())
        AND execution_status = 'SUCCESS'
    ORDER BY start_time DESC
    LIMIT 1000
    """
    
    cursor = connection.cursor()
    cursor.execute(query)
    
    results = []
    for row in cursor.fetchall():
        tag = extract_tag(row[1])  # query_text
        
        results.append({
            'query_id': row[0],
            'model': tag.get('dbt_model') if tag else 'unknown',
            'environment': tag.get('dbt_env') if tag else 'unknown',
            'user': row[2],
            'warehouse_size': row[3],
            'execution_ms': row[4],
            'bytes_scanned': row[5],
            'timestamp': row[6]
        })
    
    return results

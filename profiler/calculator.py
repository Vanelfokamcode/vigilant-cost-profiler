"""Calculate actual costs from query metadata"""


# Snowflake pricing (credits per hour)
WAREHOUSE_CREDITS = {
    'X-Small': 1,
    'Small': 2,
    'Medium': 4,
    'Large': 8,
    'X-Large': 16,
    '2X-Large': 32,
    '3X-Large': 64,
    '4X-Large': 128,
}


def calculate_query_cost(execution_ms, warehouse_size, cost_per_credit=2.0):
    """
    Calculate Snowflake query cost
    
    Args:
        execution_ms: Query execution time in milliseconds
        warehouse_size: Warehouse size (e.g., 'Medium')
        cost_per_credit: Cost per credit in USD
        
    Returns:
        Estimated cost in USD
    """
    credits_per_hour = WAREHOUSE_CREDITS.get(warehouse_size, 1)
    execution_hours = execution_ms / (1000 * 3600)
    credits_used = execution_hours * credits_per_hour
    
    return round(credits_used * cost_per_credit, 4)


def summarize_by_model(queries):
    """
    Group queries by model and calculate totals
    
    Args:
        queries: List of query dicts from get_recent_queries()
        
    Returns:
        Dict of model costs
    """
    summary = {}
    
    for q in queries:
        model = q['model']
        
        if model not in summary:
            summary[model] = {
                'executions': 0,
                'total_time_ms': 0,
                'total_cost': 0.0,
                'environment': q['environment']
            }
        
        summary[model]['executions'] += 1
        summary[model]['total_time_ms'] += q['execution_ms']
        summary[model]['total_cost'] += calculate_query_cost(
            q['execution_ms'], 
            q['warehouse_size']
        )
    
    return summary

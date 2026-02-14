{% macro cost_tag() %}
/* {{ {"model": model.name, "env": target.name, "timestamp": modules.datetime.datetime.now().isoformat()} | tojson }} */
{% endmacro %}

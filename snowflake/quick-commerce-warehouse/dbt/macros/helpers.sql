{# Read one field from a JSON column on Snowflake or DuckDB. #}
{% macro json_field(column, field, type) -%}
  {%- if target.type == 'snowflake' -%}
    {{ column }}:{{ field }}::{{ type }}
  {%- else -%}
    cast({{ column }} ->> '$.{{ field }}' as {{ type }})
  {%- endif -%}
{%- endmacro %}

{% macro timestamp_with_zone() -%}
  {{ 'timestamp_tz' if target.type == 'snowflake' else 'timestamptz' }}
{%- endmacro %}

{# Oldest load time an incremental run still has to read. #}
{% macro reload_from() -%}
  (select coalesce(max(_loaded_at), cast('1900-01-01' as {{ timestamp_with_zone() }}))
          - interval '{{ var("lookback_minutes") }} minutes'
   from {{ this }})
{%- endmacro %}

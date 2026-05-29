"""
Core generator module — handles SVG template rendering with data.

This mirrors the logic from scripts/generate.py but as an importable module
with a clean API for the interactive studio.
"""

import csv
import json
import re
from pathlib import Path


def parse_template(template_path):
    """Read SVG template and extract placeholder info.

    Returns (content_string, set_of_placeholder_names).
    """
    with open(template_path) as f:
        content = f.read()

    # Find all placeholders (simple names only, no filters/defaults)
    placeholders = re.findall(r"\{\{(\w+)(?:\|[^}]+)?\}\}", content)
    return content, set(placeholders)


def render_template(template_content, row):
    """Replace {{placeholders}} with data values, supporting defaults and filters.

    Supports:
      - Simple replacement: {{title}} -> row["title"]
      - Filters: {{value|upper}}, {{value|lower}}, {{value|capitalize}}
      - Defaults: {{var|default:fallback}}
      - Conditional blocks: {% if show_header %}...{% endif %}
      - Loop blocks: {% for item in items %}...{% endfor %}
    """
    result = template_content

    # --- Conditional blocks {% if VAR %}...{% endif %} ---
    def replace_conditional(match):
        inner = match.group(1).strip()
        lines = inner.split("\n", 1)
        condition_line = lines[0].strip()
        body = lines[1] if len(lines) > 1 else ""

        cond_match = re.match(r"^if\s+(\w+)$", condition_line)
        if not cond_match:
            return match.group(0)

        var_name = cond_match.group(1)
        var_value = row.get(var_name, "")
        is_truthy = bool(var_value) and var_value.lower() not in ("false", "0", "no", "")
        return body if is_truthy else ""

    result = re.sub(
        r"{%\s*(if\s+\w+)\s*%}(.*?){%\s*endif\s*%}",
        replace_conditional,
        result,
        flags=re.DOTALL,
    )

    # --- Loop blocks {% for VAR in LIST_VAR %}...{% endfor %} ---
    def replace_loop(match):
        inner = match.group(1).strip()
        lines = inner.split("\n", 1)
        loop_header = lines[0].strip()
        body = lines[1] if len(lines) > 1 else ""

        loop_match = re.match(r"^for\s+(\w+)\s+in\s+(\w+)$", loop_header)
        if not loop_match:
            return match.group(0)

        item_var = loop_match.group(1)
        list_var = loop_match.group(2)
        items = row.get(list_var, [])

        if not isinstance(items, list):
            return ""

        parts = []
        for item in items:
            if isinstance(item, dict):
                item_result = body
                for key, val in item.items():
                    item_result = item_result.replace(
                        "{{" + item_var + "." + key + "}}", str(val)
                    )
                parts.append(item_result)
            else:
                parts.append(body.replace("{{" + item_var + "}}", str(item)))
        return "\n".join(parts)

    result = re.sub(
        r"{%\s*(for\s+\w+\s+in\s+\w+)\s*%}(.*?){%\s*endfor\s*%}",
        replace_loop,
        result,
        flags=re.DOTALL,
    )

    # --- Simple placeholder replacement with filters ---
    def replace_placeholder(match):
        expr = match.group(1).strip()
        parts = expr.split("|")
        var_name = parts[0].strip()
        filters = [f.strip().lower() for f in parts[1:]]

        value = row.get(var_name, match.group(0))

        for f in filters:
            if f == "upper":
                value = str(value).upper()
            elif f == "lower":
                value = str(value).lower()
            elif f == "capitalize":
                value = str(value).capitalize()
            elif f.startswith("default:"):
                default_val = f.split(":", 1)[1]
                if not value or value == match.group(0):
                    value = default_val

        return str(value)

    result = re.sub(r"\{\{([^}]+)\}\}", replace_placeholder, result)
    return result


def generate_from_template(template_path, data_path, output_dir, prefix=None):
    """Generate infographics from template + data file.

    Args:
        template_path: Path to SVG template.
        data_path: Path to JSON or CSV data file.
        output_dir: Directory to write output SVGs.
        prefix: Optional filename prefix.

    Returns:
        List of paths to generated SVG files.
    """
    template_content, placeholders = parse_template(template_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Read data
    data_path = Path(data_path)
    if data_path.suffix == ".json":
        with open(data_path) as f:
            data = json.load(f)
        # Handle JSON object with array key
        if isinstance(data, dict):
            for key in ("data", "rows", "items", "records", "infographics"):
                if key in data and isinstance(data[key], list):
                    data = data[key]
                    break
    elif data_path.suffix == ".csv":
        with open(data_path) as f:
            reader = csv.DictReader(f)
            data = list(reader)
    else:
        raise ValueError(f"Unsupported data format: {data_path.suffix}")

    results = []
    for i, row in enumerate(data):
        slug = row.get("slug", row.get("title", f"infographic-{i+1}"))
        safe_slug = re.sub(r"[^a-zA-Z0-9_-]", "-", slug).strip("-").lower()
        if prefix:
            safe_slug = f"{prefix}-{safe_slug}"

        output_path = output_dir / f"{safe_slug}.svg"
        rendered = render_template(template_content, row)
        output_path.write_text(rendered)
        results.append(str(output_path))

    return results

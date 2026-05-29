#!/usr/bin/env python3
"""
Infographic Studio — SVG Template Generator

Reads an SVG template with {{placeholder}} markers and a CSV/JSON data file,
then generates one SVG output per data row.

Usage:
    python scripts/generate.py \\
        --template templates/my-template.svg \\
        --data examples/data.csv \\
        --output output/

    python scripts/generate.py \\
        --template templates/my-template.svg \\
        --data examples/data.json \\
        --output output/ \\
        --prefix my_infographic
"""

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate SVG infographics from a template and data file."
    )
    parser.add_argument(
        "--template", "-t",
        required=True,
        type=Path,
        help="Path to SVG template with {{placeholder}} markers.",
    )
    parser.add_argument(
        "--data", "-d",
        required=True,
        type=Path,
        help="Path to CSV or JSON data file.",
    )
    parser.add_argument(
        "--output", "-o",
        required=True,
        type=Path,
        help="Output directory for generated SVG files.",
    )
    parser.add_argument(
        "--prefix", "-p",
        default="infographic",
        help="Prefix for output filenames (default: 'infographic').",
    )
    parser.add_argument(
        "--format",
        default="svg",
        choices=["svg"],
        help="Output format (default: svg).",
    )
    return parser.parse_args(argv)


def load_template(path: Path) -> str:
    """Load SVG template, return as string."""
    if not path.exists():
        print(f"ERROR: Template file not found: {path}", file=sys.stderr)
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def load_data(path: Path) -> list[dict]:
    """Load CSV or JSON data file, return list of dicts."""
    if not path.exists():
        print(f"ERROR: Data file not found: {path}", file=sys.stderr)
        sys.exit(1)

    ext = path.suffix.lower()

    if ext == ".csv":
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        if not rows:
            print(f"ERROR: CSV file is empty or has no data rows: {path}", file=sys.stderr)
            sys.exit(1)
        return rows

    elif ext == ".json":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            # Try common keys for row arrays
            for key in ("data", "rows", "items", "records", "infographics"):
                if key in data and isinstance(data[key], list):
                    return data[key]
            print(
                f"ERROR: JSON object must contain a 'data', 'rows', or 'items' array. "
                f"Got keys: {list(data.keys())}",
                file=sys.stderr,
            )
            sys.exit(1)
        elif isinstance(data, list):
            return data
        else:
            print(
                f"ERROR: JSON must be an array or object with a data array. Got {type(data).__name__}",
                file=sys.stderr,
            )
            sys.exit(1)

    else:
        print(f"ERROR: Unsupported data format '{ext}'. Use .csv or .json.", file=sys.stderr)
        sys.exit(1)


def find_placeholders(template: str) -> set[str]:
    """Find all {{placeholder}} names in the template."""
    return set(re.findall(r"\{\{(\w+)\}\}", template))


def fill_template(template: str, row: dict) -> str:
    """Replace {{placeholders}} with values from row dict.
    
    Supports:
      - Simple replacement: {{title}} -> row["title"]
      - Conditional blocks: {% if show_header %}...{% endif %}
      - Loop blocks: {% for item in items %}...{% endfor %}
      - Filters: {{value|upper}}, {{value|lower}}, {{value|capitalize}}
    """
    result = template

    # --- Conditional blocks {% if VAR %}...{% endif %} ---
    def replace_conditional(match):
        inner = match.group(1).strip()
        # Split on first newline to get condition
        lines = inner.split("\n", 1)
        condition_line = lines[0].strip()
        body = lines[1] if len(lines) > 1 else ""

        # Parse {% if VAR %}
        cond_match = re.match(r"^if\s+(\w+)$", condition_line)
        if not cond_match:
            return match.group(0)  # leave as-is if malformed

        var_name = cond_match.group(1)
        var_value = row.get(var_name, "")
        # Truthy check: non-empty string, not "false", not "0"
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
                # Replace {{item_var.field}} in body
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


def sanitize_filename(name: str) -> str:
    """Remove characters unsafe for filenames."""
    return re.sub(r"[^\w\-]", "_", name)


def generate(args):
    """Main generation logic."""
    template_str = load_template(args.template)
    data_rows = load_data(args.data)
    placeholders = find_placeholders(template_str)

    # Ensure output directory exists
    args.output.mkdir(parents=True, exist_ok=True)

    print(f"Template: {args.template}")
    print(f"Data:     {args.data} ({len(data_rows)} rows)")
    print(f"Output:   {args.output}/")
    print(f"Placeholders found: {sorted(placeholders)}")
    print()

    generated = []
    for i, row in enumerate(data_rows):
        # Check which placeholders are missing from this row
        missing = placeholders - set(row.keys())
        if missing:
            print(f"  Row {i+1}: WARNING — missing placeholders: {missing}")

        filled_svg = fill_template(template_str, row)

        # Build output filename
        slug = sanitize_filename(row.get("slug", row.get("title", f"row-{i+1}")))[:60]
        filename = f"{args.prefix}-{slug}.svg"
        out_path = args.output / filename

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(filled_svg)

        generated.append(out_path)
        print(f"  [{i+1}/{len(data_rows)}] {filename}")

    print(f"\nDone! Generated {len(generated)} file(s) in {args.output}/")
    return generated


if __name__ == "__main__":
    args = parse_args()
    generate(args)

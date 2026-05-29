#!/usr/bin/env python3
"""
Infographic Studio — Interactive CLI
Generate, preview, tweak, and export infographics from templates + data.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from infographic_studio.generator import generate_from_template


STUDIO_DIR = Path(__file__).parent.parent.parent
TEMPLATES_DIR = STUDIO_DIR / "templates"
EXAMPLES_DIR = STUDIO_DIR / "examples"
OUTPUT_DIR = STUDIO_DIR / "output"


def clear():
    os.system("clear" if os.name == "posix" else "cls")


def print_header():
    clear()
    print("=" * 60)
    print("  🎨 INFOGRAPHIC STUDIO")
    print("  Generate, preview, tweak & export infographics")
    print("=" * 60)
    print()


def list_templates():
    templates = list(TEMPLATES_DIR.glob("*.svg"))
    if not templates:
        print("  ⚠️  No templates found in templates/")
        return []
    print("  Available Templates:")
    for i, t in enumerate(templates, 1):
        # Read first line to get a description
        content = t.read_text()
        title_line = [l for l in content.split("\n") if "{{title}}" in l]
        desc = "has title placeholder" if title_line else "no title placeholder"
        print(f"  {i}. {t.stem} ({desc})")
    return templates


def list_data_files():
    data_files = list(EXAMPLES_DIR.glob("*.json")) + list(EXAMPLES_DIR.glob("*.csv"))
    if not data_files:
        print("  ⚠️  No data files found in examples/")
        return []
    print("  Available Data Files:")
    for i, f in enumerate(data_files, 1):
        size = f.stat().st_size
        print(f"  {i}. {f.name} ({size} bytes)")
    return data_files


def list_outputs():
    outputs = list(OUTPUT_DIR.glob("*.svg"))
    if not outputs:
        print("  ⚠️  No generated outputs yet")
        return []
    print("  Generated Infographics:")
    for i, f in enumerate(outputs, 1):
        size = f.stat().st_size
        print(f"  {i}. {f.name} ({size} bytes)")
    return outputs


def preview_svg(svg_path):
    """Open SVG in browser for preview."""
    path = Path(svg_path)
    if not path.exists():
        print(f"  ❌ File not found: {svg_path}")
        return
    abs_path = path.resolve()
    webbrowser.open(f"file://{abs_path}")
    print(f"  👁️  Opened {path.name} in browser")


def export_to_png(svg_path, scale=2):
    """Export SVG to PNG using available backend."""
    path = Path(svg_path)
    out_path = path.with_suffix(".png")

    backends = [
        ("cairosvg", ["cairosvg", str(path), "-o", str(out_path), "--scale", str(scale)]),
        ("rsvg-convert", ["rsvg-convert", "-w", str(800 * scale), "-o", str(out_path), str(path)]),
    ]

    for name, cmd in backends:
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=30)
            print(f"  ✅ Exported to {out_path.name} (via {name})")
            return True
        except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            continue

    # Try Python cairosvg library
    try:
        import cairosvg
        with open(path) as f:
            svg_data = f.read()
        cairosvg.svg2png(bytestring=svg_data, write_to=str(out_path), scale=scale)
        print(f"  ✅ Exported to {out_path.name} (via cairosvg lib)")
        return True
    except ImportError:
        pass

    print("  ❌ No SVG converter found. Install one:")
    print("     pip install cairosvg")
    print("     brew install librsvg")
    return False


def quick_edit(svg_path):
    """Open SVG in default editor for quick tweaks."""
    path = Path(svg_path)
    if not path.exists():
        print(f"  ❌ File not found: {svg_path}")
        return

    # Try common editors
    editors = ["code", "vim", "nano", "open -t"]
    for editor in editors:
        try:
            if editor == "open -t":
                subprocess.run(["open", "-t", str(path)], check=True)
            else:
                subprocess.run([editor, str(path)], check=True)
            print(f"  ✏️  Opened {path.name} for editing")
            return
        except FileNotFoundError:
            continue
    print("  ❌ No editor found. Open manually: {path}")


def generate_flow():
    """Interactive generate flow."""
    print_header()
    print("  📄 GENERATE INFOGRAPHICS")
    print()

    templates = list_templates()
    if not templates:
        input("\n  Press Enter to return...")
        return

    print()
    t_idx = int(input("  Select template number: ")) - 1
    if t_idx < 0 or t_idx >= len(templates):
        print("  Invalid selection")
        input()
        return
    template = templates[t_idx]

    print_header()
    print("  📄 SELECT DATA")
    print()
    data_files = list_data_files()
    if not data_files:
        input("\n  Press Enter to return...")
        return

    print()
    d_idx = int(input("  Select data file number: ")) - 1
    if d_idx < 0 or d_idx >= len(data_files):
        print("  Invalid selection")
        input()
        return
    data_file = data_files[d_idx]

    print()
    prefix = input("  Output filename prefix (or blank for auto): ").strip()

    print(f"\n  🚀 Generating from {template.name} × {data_file.name}...")
    try:
        result = generate_from_template(
            str(template),
            str(data_file),
            str(OUTPUT_DIR),
            prefix=prefix or None,
        )
        print(f"\n  ✅ Generated {len(result)} infographic(s):")
        for r in result:
            print(f"     • {Path(r).name}")
    except Exception as e:
        print(f"\n  ❌ Error: {e}")

    input("\n  Press Enter to continue...")


def preview_flow():
    """Interactive preview flow."""
    print_header()
    print("  👁️  PREVIEW & EXPORT")
    print()

    outputs = list_outputs()
    if not outputs:
        input("\n  Press Enter to return...")
        return

    print()
    o_idx = int(input("  Select output number: ")) - 1
    if o_idx < 0 or o_idx >= len(outputs):
        print("  Invalid selection")
        input()
        return
    output = outputs[o_idx]

    print(f"\n  What do you want to do with {output.name}?")
    print("  1. Preview in browser")
    print("  2. Export to PNG")
    print("  3. Open for editing")
    print("  4. Back")
    choice = input("\n  Choice: ").strip()

    if choice == "1":
        preview_svg(output)
    elif choice == "2":
        export_to_png(output)
    elif choice == "3":
        quick_edit(output)
    elif choice == "4":
        return

    input("\n  Press Enter to continue...")


def batch_export_flow():
    """Export all SVGs to PNG."""
    print_header()
    print("  📦 BATCH EXPORT")
    print()

    outputs = list_outputs()
    if not outputs:
        input("\n  Press Enter to return...")
        return

    print()
    scale = input("  Scale factor (1-4, default 2): ").strip()
    scale = int(scale) if scale.isdigit() else 2

    print(f"\n  🚀 Exporting {len(outputs)} SVGs at {scale}x...")
    success = 0
    for o in outputs:
        if export_to_png(o, scale):
            success += 1

    print(f"\n  ✅ Exported {success}/{len(outputs)} successfully")
    input("\n  Press Enter to continue...")


def new_template_flow():
    """Guide user through creating a new template."""
    print_header()
    print("  🆕 CREATE NEW TEMPLATE")
    print()
    print("  To create a new template, design an SVG file with")
    print("  {{placeholder}} markers for dynamic content.")
    print()
    print("  Example placeholders:")
    print("    {{title}}         — Main heading")
    print("    {{subtitle}}      — Sub heading")
    print("    {{s1_label}}      — Section 1 label")
    print("    {{s1_desc}}       — Section 1 description")
    print("    {{c1_start}}      — Color hex (without #)")
    print("    {{footer}}        — Footer text")
    print()
    print("  Default values: {{var|default:value}}")
    print()
    print("  Place your .svg file in the templates/ folder")
    print("  and your .json/.csv data in the examples/ folder")
    print()
    print("  Tip: Copy an existing template as starting point:")
    print("    cp templates/funnel-infographic.svg templates/my-design.svg")
    print()

    # Option to duplicate existing template
    templates = list_templates()
    if templates:
        print("  Want to duplicate an existing template?")
        for i, t in enumerate(templates, 1):
            print(f"  {i}. {t.name}")
        print(f"  {len(templates) + 1}. No, I'll create from scratch")
        print()
        choice = input("  Choice: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(templates):
            src = templates[int(choice) - 1]
            new_name = input("  New template name (e.g. my-layout): ").strip()
            if new_name:
                dst = TEMPLATES_DIR / f"{new_name}.svg"
                shutil.copy(src, dst)
                print(f"  ✅ Created {dst.name} from {src.name}")
                quick_edit(dst)

    input("\n  Press Enter to continue...")


def main_menu():
    while True:
        print_header()
        print("  MAIN MENU")
        print()
        print("  1. 📄 Generate infographics (template + data)")
        print("  2. 👁️  Preview / Export / Edit outputs")
        print("  3. 📦 Batch export all to PNG")
        print("  4. 🆕 Create new template")
        print("  5. 📋 List templates & data files")
        print("  6. ❌ Exit")
        print()

        choice = input("  Choice: ").strip()

        if choice == "1":
            generate_flow()
        elif choice == "2":
            preview_flow()
        elif choice == "3":
            batch_export_flow()
        elif choice == "4":
            new_template_flow()
        elif choice == "5":
            print_header()
            print("  📋 INVENTORY")
            print()
            list_templates()
            print()
            list_data_files()
            print()
            list_outputs()
            input("\n  Press Enter to continue...")
        elif choice == "6":
            print("\n  👋 Bye!")
            sys.exit(0)


if __name__ == "__main__":
    main_menu()

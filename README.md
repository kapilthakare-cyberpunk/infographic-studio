# Infographic Studio

A reusable workflow for generating data-driven infographic variations from SVG templates and CSV/JSON data.

## Overview

Infographic Studio lets you:

- Define an **SVG template** with placeholders (e.g. `{{title}}`, `{{value}}`, `{{color}}`)
- Supply a **data file** (CSV or JSON) with one row per infographic variation
- Generate **multiple output files** — one per data row — as SVG, PNG, or PDF

## Folder Structure

```
infographic-studio/
├── README.md          # This file
├── templates/         # SVG template files with {{placeholder}} markers
├── scripts/           # Python scripts for generation & export
├── examples/          # Sample data files and templates to get started
└── output/            # Generated infographics land here
```

## Quick Start

### 1. Create an SVG Template

Place an SVG file in `templates/` with `{{placeholder}}` markers for values you want to inject.

Example (`templates/bar-chart.svg`):

```svg
<svg width="400" height="300">
  <rect x="50" y="{{bar_y}}" width="{{bar_width}}" fill="{{bar_color}}" />
  <text x="50" y="20">{{title}}</text>
</svg>
```

### 2. Prepare a Data File

Create a CSV or JSON file in `examples/` with columns/keys matching your placeholders.

CSV example (`examples/data.csv`):

```csv
title,bar_y,bar_width,bar_color
Q1 Sales,200,100,#4A90D9
Q2 Sales,150,150,#50E3C2
Q3 Sales,100,200,#F5A623
```

### 3. Run the Generator

```bash
python scripts/generate.py \
  --template templates/bar-chart.svg \
  --data examples/data.csv \
  --output output/
```

This produces one SVG file per row in `output/`.

### 4. Export to PNG/PDF

```bash
python scripts/export.py \
  --input output/*.svg \
  --format png
```

Requires [CairoSVG](https://cairosvg.org/) or [Inkscape](https://inkscape.org/) for PNG/PDF export.

## Dependencies

- Python 3.8+
- (Optional) `cairosvg` for PNG/PDF export: `pip install cairosvg`
- (Optional) `svgutils` for layout composition

## Workflow

```
Data (CSV/JSON) ──┐
                  ├──> generate.py ──> SVG files ──> export.py ──> PNG / PDF
SVG Template ─────┘
```

## License

MIT

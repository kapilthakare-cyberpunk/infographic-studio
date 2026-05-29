#!/bin/bash
# Quick generate: ./quick-gen.sh <template> <data>
cd "$(dirname "$0")"
TEMPLATE=${1:-templates/funnel-infographic.svg}
DATA=${2:-examples/rental-data.json}
python3 scripts/generate.py --template "$TEMPLATE" --data "$DATA" --output output/
echo ""
echo "Generated files in output/"
ls -la output/

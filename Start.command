#!/bin/bash
cd "$(dirname "$0")" || exit 1
for py in .venv/bin/python python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if "$py" -c "from PyQt6.QtWidgets import QApplication; import matplotlib, numpy, scipy, openpyxl" 2>/dev/null; then
    exec "$py" studio.py
  fi
done
echo "Please run Setup_Mac.command first. See README.md."
read -r

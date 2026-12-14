#!/bin/bash
set -eu
cd "$(dirname "$0")"
py=.venv/bin/python
if [[ ! -x "$py" ]]; then
    echo "From this folder, run bash Setup_Mac.command first."
    exit 1
fi
if ! "$py" -c 'import matplotlib, numpy, scipy, openpyxl
from pathlib import Path
from PyQt6.QtCore import QLibraryInfo
from PyQt6.QtWidgets import QApplication
p = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))
if not (p / "platforms/libqcocoa.dylib").is_file():
    raise SystemExit("The installed PyQt6 package is missing its Cocoa library.")'; then
    echo "Check that the project is stored locally and run bash Setup_Mac.command."
    exit 1
fi
exec "$py" studio.py "$@"

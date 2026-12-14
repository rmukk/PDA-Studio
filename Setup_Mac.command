#!/bin/bash
set -eu
cd "$(dirname "$0")"
echo "Set up .venv and install the dependencies listed in requirements.txt? [y/N]"
read -r answer
[[ "$answer" == y || "$answer" == Y ]] || exit 0
for py in .venv/bin/python python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
    if "$py" -c 'import sys; sys.exit(sys.version_info < (3,11))' 2>/dev/null; then
        if [[ "$py" != .venv/bin/python ]]; then "$py" -m venv .venv; fi
        .venv/bin/python -m pip install -r requirements.txt
        if ! .venv/bin/python -c 'from pathlib import Path
from PyQt6.QtCore import QLibraryInfo
p = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))
raise SystemExit(not (p / "platforms/libqcocoa.dylib").is_file())'; then
            .venv/bin/python -m pip install --force-reinstall PyQt6
        fi
        QT_QPA_PLATFORM=offscreen bash Start.command --check-startup
        exec bash Start.command
    fi
done
echo "Install Python 3.11 or 3.12 first. See README.md."
exit 1

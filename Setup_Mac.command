#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "Create a local .venv and install packages from requirements.txt? [y/N]"
read -r answer
[[ "$answer" == y || "$answer" == Y ]] || exit 0
for py in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if "$py" -c 'import sys; sys.exit(sys.version_info < (3,11))' 2>/dev/null; then
    "$py" -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    exec bash Start.command
  fi
done
echo "Install Python 3.11 or 3.12 first. See README.md."
read -r

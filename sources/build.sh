#!/bin/sh
# Build every font into fonts/ (needs uv: https://docs.astral.sh/uv/).
set -e
cd "$(dirname "$0")/.."
uv run --locked scripts/build.py

#!/usr/bin/env bash
# One-time setup for building the character headless: Blender as a Python module (bpy),
# the MPFB2 (MakeHuman for Blender) extension, and MakeHuman's eye mesh.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DEPS="${DEPS:-$HERE/.deps}"
mkdir -p "$DEPS"

# 1. bpy 5.3 needs Python 3.13
if [ ! -x "$DEPS/venv/bin/python" ]; then
  python3.13 -m venv "$DEPS/venv"
  "$DEPS/venv/bin/pip" install -q "bpy==5.3.0" numpy
fi

# 2. MPFB2, pinned, linked as a Blender user extension
if [ ! -d "$DEPS/mpfb2" ]; then
  git clone -q https://github.com/makehumancommunity/mpfb2.git "$DEPS/mpfb2"
  git -C "$DEPS/mpfb2" checkout -q d9648f3257a0b9712281d466245f30d656250154
fi
EXT="$("$DEPS/venv/bin/python" -c "import bpy;print(bpy.utils.user_resource('EXTENSIONS'))")/user_default"
mkdir -p "$EXT" && ln -sfn "$DEPS/mpfb2/src/mpfb" "$EXT/mpfb"

# 3. MakeHuman high-poly eyes (only that folder of the repo)
if [ ! -f "$DEPS/makehuman/makehuman/data/eyes/high-poly/high-poly.mhclo" ]; then
  git clone -q --depth 1 --filter=blob:none --no-checkout https://github.com/makehumancommunity/makehuman.git "$DEPS/makehuman"
  git -C "$DEPS/makehuman" checkout -q HEAD -- makehuman/data/eyes
fi
echo "Ready. Build with:"
echo "  MH_EYES=$DEPS/makehuman/makehuman/data/eyes/high-poly/high-poly.mhclo $DEPS/venv/bin/python $HERE/build.py"

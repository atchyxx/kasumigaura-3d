#!/bin/bash
# データの加工から 4K 静止画と Web 用データまで作り直す
cd "$(dirname "$0")"; BL=/Applications/Blender.app/Contents/MacOS/Blender; PY=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
set -e; $PY src/features.py; $PY src/trees.py; $BL -b -P src/blender_build.py; $BL -b 霞ヶ浦.blend -P src/web_export.py; $PY src/wide.py; $PY src/glow.py
[ "$1" = nostill ] || { $BL -b 霞ヶ浦.blend -P src/shot.py -- hero 3840 160 霞ヶ浦_1_土浦から湖_4K.png; $BL -b 霞ヶ浦.blend -P src/shot.py -- tsukuba 3840 160 霞ヶ浦_2_湖から筑波山_4K.png; }
echo ALL_OK

#!/bin/bash
# 全工程。作曲(compose)は選び終えた結果が score.json にある。譜面検査 → 演奏 → 発音 → 混合と測定 → 書き出し
set -e; cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1; PY=../.venv/bin/python
mkdir -p ../build; g++ -Ofast -march=native -shared -fPIC -o ../build/libphys.so phys.cpp; node ir.cjs
$PY check.py | head -6; $PY perform.py; $PY render.py $STEMS; $PY measure.py; $PY balance.py; $PY mix.py; $PY build.py

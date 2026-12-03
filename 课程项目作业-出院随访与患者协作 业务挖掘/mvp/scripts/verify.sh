#!/usr/bin/env bash
# 一键验证：建环境 → 装依赖 → pytest → harness → 语法编译检查。
# 用法：cd mvp && bash scripts/verify.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
  echo "[1/4] 创建虚拟环境"
  python3 -m venv .venv
else
  echo "[1/4] 复用已有虚拟环境"
fi

echo "[2/4] 安装依赖"
.venv/bin/pip install -q -r requirements.txt

echo "[3/4] pytest 回归"
.venv/bin/python -m pytest -q

echo "[4/4] Harness 评估与语法检查"
.venv/bin/python harness/run_eval.py
.venv/bin/python -m compileall -q app harness tests

echo "== 全部检查通过 =="

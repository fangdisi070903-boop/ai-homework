"""用真实 LLM 跑一次 Agent，打印工具调用与轨迹摘要。

前置：配置 LLM_ENABLED / LLM_BASE_URL / LLM_API_KEY / LLM_MODEL。
用法：cd mvp && .venv/bin/python scripts/llm_smoke.py
"""
import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app import agent, llm  # noqa: E402


def main() -> int:
    if not llm.is_enabled():
        print("未启用 LLM：请设置 LLM_ENABLED=1 与 LLM_BASE_URL（可选 LLM_API_KEY）。")
        print("脚本会以规则引擎跑通，但不会产生真实模型调用。")
        return 2

    user = {
        "username": "smoke_tester",
        "name": "冒烟测试",
        "role": "doctor",
        "dept": "心内科",
        "tenant": "qinghe",
    }
    result = agent.run(user, "心衰患者出院后多久做第一次随访？", session_id="llm-smoke")
    trace = agent.get_trace(result["run_id"]) or {}

    print(json.dumps({
        "engine": result["engine"],
        "model": result["model"],
        "llm_calls": result["llm_calls"],
        "tool_calls": result["tool_calls"],
        "need_human": result["need_human"],
        "sources": result["sources"],
        "answer": result["answer"],
        "phases": [s.get("phase") for s in trace.get("steps", [])],
        "tools": [s.get("tool") for s in trace.get("steps", []) if s.get("phase") == "act"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

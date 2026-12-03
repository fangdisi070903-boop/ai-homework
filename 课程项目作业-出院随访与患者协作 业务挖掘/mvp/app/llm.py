"""OpenAI 兼容的 LLM 客户端（可选启用，失败自动降级）。

配置（环境变量）：
  LLM_ENABLED=1                 启用真实模型规划；不设置则走确定性规则引擎
  LLM_BASE_URL=http://host/v1   OpenAI 兼容地址（末尾不带 /chat/completions）
  LLM_API_KEY=...               鉴权；本地 mock 服务可留空
  LLM_MODEL=gpt-4o-mini         模型名
  LLM_TIMEOUT=20                单次调用超时（秒）

设计约束：
- 只用标准 HTTP，不绑定厂商 SDK；
- 任何异常统一抛 `LLMError`，由 Agent 决定降级，不让调用方看到半截状态；
- 不在这里记录密钥；日志只记录模型名与耗时。
"""
import os
import time
from typing import Any, Dict, List, Optional


class LLMError(RuntimeError):
    """LLM 调用失败（网络、超时、非 2xx、返回结构异常）。"""


def is_enabled() -> bool:
    flag = os.getenv("LLM_ENABLED", "0").strip().lower()
    return flag in ("1", "true", "yes", "on") and bool(os.getenv("LLM_BASE_URL", "").strip())


def model_name() -> str:
    return os.getenv("LLM_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"


def _timeout() -> float:
    try:
        return float(os.getenv("LLM_TIMEOUT", "20"))
    except ValueError:
        return 20.0


def _endpoint() -> str:
    base = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
    if not base:
        raise LLMError("LLM_BASE_URL 未配置")
    return base + "/chat/completions"


def chat(messages: List[dict], tools: Optional[List[dict]] = None,
         temperature: float = 0.0) -> Dict[str, Any]:
    """调用一次 chat/completions，返回 content / tool_calls / usage / model。

    抛 `LLMError` 表示调用失败，调用方应当降级而不是继续。
    """
    import httpx  # 延迟导入，未启用 LLM 时不影响规则引擎

    payload: Dict[str, Any] = {
        "model": model_name(),
        "messages": messages,
        "temperature": temperature,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    headers = {"Content-Type": "application/json"}
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = "Bearer " + api_key

    started = time.time()
    try:
        response = httpx.post(_endpoint(), json=payload, headers=headers, timeout=_timeout())
        response.raise_for_status()
        data = response.json()
    except Exception as exc:  # noqa: BLE001 - 统一转成 LLMError
        raise LLMError("%s: %s" % (type(exc).__name__, exc))

    choices = data.get("choices") or []
    if not choices:
        raise LLMError("LLM 返回缺少 choices")
    message = choices[0].get("message") or {}
    return {
        "content": message.get("content") or "",
        "tool_calls": message.get("tool_calls") or [],
        "usage": data.get("usage") or {},
        "model": data.get("model") or model_name(),
        "elapsed_ms": int((time.time() - started) * 1000),
    }

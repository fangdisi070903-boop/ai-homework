"""显式 Agent 循环：plan → act → observe → answer（REQ-03 / STAGE 05 智能体）。

为什么要这一层：
- 之前 `/qa` 只是"一次检索 + 返回原文"，没有计划、没有工具选择、没有可回放的执行轨迹；
- 本模块把"患者一句话"拆成可审计的步骤：先规划要调用哪些工具，再逐个执行，
  每一步都记录输入/观测结果，最后才组织答案；超过步数上限或工具拒绝时转人工。

设计约束（与项目红线一致）：
1. 离线可复现：工具全部是本地确定性实现，不调用外部大模型；
2. 不产生不可逆动作：`record_draft` 只生成草稿，不写库，必须人工确认；
3. 医疗安全：任何涉药调整先过 `redline_check`，命中即停止并转人工；
4. 数据级权限：随访查询复用 `auth.can_read_followup`，越权直接拒绝；
5. 可追溯：每次运行生成 `run_id`，轨迹存于内存并可通过 `/agent/trace/{run_id}` 回放。
"""
import json
import re
import threading
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from . import audit, auth, llm, prompts, rules, store
from .rag import DOMAIN_ANCHORS, HUMAN_CONTACT, MED_GUARD, get_service

MAX_STEPS = 5
MAX_TRACES = 200
MAX_TURNS = 8

_FOLLOWUP_ID = re.compile(r"FU-\d{6}-\d{3}")
_DATE = re.compile(r"20\d{2}-\d{1,2}-\d{1,2}")

# 病种别名：长词优先，避免"糖尿病足"被"糖尿病"截断
DISEASE_ALIASES: List[Tuple[str, List[str]]] = [
    ("糖尿病足", ["糖尿病足"]),
    ("2型糖尿病", ["2 型糖尿病", "2型糖尿病", "糖尿病"]),
    ("心力衰竭", ["心力衰竭", "心衰"]),
    ("COPD", ["COPD", "慢阻肺"]),
    ("PCI术后", ["PCI术后", "PCI", "支架"]),
    ("脑卒中恢复期", ["脑卒中", "卒中"]),
    ("高血压", ["高血压"]),
    ("冠心病", ["冠心病"]),
]

TRACES: Dict[str, dict] = {}
SESSIONS: Dict[str, dict] = {}
_LOCK = threading.RLock()


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _extract_disease(text: str) -> Optional[str]:
    for disease, aliases in DISEASE_ALIASES:
        if any(alias in text for alias in aliases):
            return disease
    return None


def _extract_date(text: str) -> Optional[str]:
    match = _DATE.search(text or "")
    return match.group(0) if match else None


def _in_domain(text: str) -> bool:
    return any(anchor in text for anchor in DOMAIN_ANCHORS)


# ---------- 工具实现 ----------
def _tool_redline_check(user: dict, args: dict) -> dict:
    question = args.get("question", "")
    for word in MED_GUARD:
        if word in question:
            return {"ok": True, "hit": True, "word": word,
                    "message": "涉及用药调整，按医院规定不能由系统回答，已转人工：" + HUMAN_CONTACT}
    return {"ok": True, "hit": False}


def _tool_followup_query(user: dict, args: dict) -> dict:
    followup_id = args.get("followup_id", "")
    try:
        item = store.find_followup(followup_id)
    except KeyError:
        return {"ok": False, "code": 404, "reason": "not_found",
                "message": "随访任务 %s 不存在" % followup_id}
    if not auth.can_read_followup(user, item):
        return {"ok": False, "code": 403, "reason": "permission_denied",
                "message": "无权访问该患者数据，已转人工"}
    view = auth.mask_for_patient(item) if user["role"] == "patient" else item
    records = view.get("records", [])
    last = records[-1] if records else {}
    return {
        "ok": True,
        "followup_id": view["id"],
        "disease": view.get("disease"),
        "dept": view.get("dept"),
        "status": view.get("status"),
        "plan_due": view.get("plan_due"),
        "risk_level": view.get("risk_level"),
        "record_count": len(records),
        "last_record_at": last.get("at", ""),
        "last_connected": last.get("connected"),
    }


def _tool_followup_list(user: dict, args: dict) -> dict:
    limit = int(args.get("limit", 5))
    items = [f for f in store.load_followups() if auth.can_read_followup(user, f)]
    if user["role"] == "patient":
        items = [auth.mask_for_patient(f) for f in items]
    return {
        "ok": True,
        "count": len(items),
        "items": [
            {
                "followup_id": f["id"],
                "disease": f.get("disease"),
                "status": f.get("status"),
                "plan_due": f.get("plan_due"),
            }
            for f in items[:limit]
        ],
    }


def _tool_plan_build(user: dict, args: dict) -> dict:
    if not (auth.can(user, "followups:plan") or auth.can(user, "followups:write:all")):
        return {"ok": False, "code": 403, "reason": "permission_denied",
                "message": "当前角色无权生成随访计划，已转人工"}
    disease = args.get("disease")
    discharge_date = args.get("discharge_date")
    if not disease or not discharge_date:
        return {"ok": False, "code": 400, "reason": "missing_args",
                "message": "生成计划需要病种与出院日期（YYYY-MM-DD）"}
    try:
        plan = rules.build_plan(discharge_date, disease)
    except ValueError:
        return {"ok": False, "code": 400, "reason": "bad_date",
                "message": "出院日期格式应为 YYYY-MM-DD"}
    return {"ok": True, "plan": plan}


def _tool_stats_query(user: dict, args: dict) -> dict:
    if not (auth.can(user, "stats:read:all") or auth.can(user, "stats:read:dept")):
        return {"ok": False, "code": 403, "reason": "permission_denied",
                "message": "当前角色无权查看统计，已转人工"}
    items = store.load_followups()
    if not auth.can(user, "stats:read:all"):
        items = [f for f in items if f.get("dept") == user.get("dept")]
    total = len(items)
    done = len([f for f in items if f["status"] == "已完成"])
    return {
        "ok": True,
        "scope": "全院" if auth.can(user, "stats:read:all") else user.get("dept"),
        "total": total,
        "completed": done,
        "completion_rate": round(done / total * 100, 1) if total else 0.0,
        "definition": "完成随访率 = 完成随访表例数 ÷ 应随访例数（质控办口径，EV-12）",
    }


def _tool_record_draft(user: dict, args: dict) -> dict:
    """只生成草稿，不写库：写库必须走 /followups/{id}/records 并由人工确认。"""
    followup_id = args.get("followup_id", "")
    try:
        item = store.find_followup(followup_id)
    except KeyError:
        return {"ok": False, "code": 404, "reason": "not_found",
                "message": "随访任务 %s 不存在" % followup_id}
    if not auth.can_read_followup(user, item):
        return {"ok": False, "code": 403, "reason": "permission_denied",
                "message": "无权操作该患者数据，已转人工"}
    if not (auth.can(user, "followups:record") or auth.can(user, "followups:write:all")):
        return {"ok": False, "code": 403, "reason": "permission_denied",
                "message": "当前角色无权录入随访记录，已转人工"}
    connected = bool(args.get("connected"))
    draft = {
        "followup_id": followup_id,
        "connected": connected,
        "symptoms": args.get("symptoms", ""),
        "adherence": args.get("adherence", ""),
        "followup_action": args.get("followup_action", ""),
        "note": args.get("note", ""),
    }
    if not connected and not draft["followup_action"].strip():
        return {"ok": False, "code": 400, "reason": "missing_followup_action",
                "message": "未接通时必须填写后续动作（重拨 / 短信 / 转人工指派）"}
    return {"ok": True, "draft": draft, "written": False,
            "message": "已生成记录草稿，尚未写入；请人工确认后调用记录接口提交"}


def _tool_kb_search(user: dict, args: dict) -> dict:
    if not auth.can(user, "qa:use"):
        return {"ok": False, "code": 403, "reason": "permission_denied",
                "message": "当前角色无问答权限"}
    result = get_service().answer(args.get("question", ""))
    result["ok"] = True
    return result


def _tool_escalate(user: dict, args: dict) -> dict:
    reason = args.get("reason", "manual")
    return {"ok": True, "need_human": True, "reason": reason,
            "message": args.get("message") or ("已转人工：" + HUMAN_CONTACT)}


TOOLS = {
    "redline_check": _tool_redline_check,
    "followup_query": _tool_followup_query,
    "followup_list": _tool_followup_list,
    "plan_build": _tool_plan_build,
    "stats_query": _tool_stats_query,
    "record_draft": _tool_record_draft,
    "kb_search": _tool_kb_search,
    "escalate": _tool_escalate,
}

TOOL_DOCS = {
    "redline_check": "检查是否涉及用药调整等医疗红线",
    "followup_query": "按随访单号查询任务状态（数据级鉴权）",
    "followup_list": "列出当前用户可见的随访任务",
    "plan_build": "按病种与出院日期生成随访计划（需计划权限）",
    "stats_query": "按角色范围计算随访完成率",
    "record_draft": "生成随访记录草稿（不写库）",
    "kb_search": "检索院内知识库并返回出处",
    "escalate": "转人工并返回联系方式",
}


# ---------- 规划 ----------
def _is_followup_list_intent(text: str) -> bool:
    return any(k in text for k in ["我的随访", "随访任务", "任务列表", "有哪些随访", "待随访任务"])


def _is_stats_intent(text: str) -> bool:
    return any(k in text for k in ["完成率", "统计", "完成随访表"])


def _is_plan_intent(text: str) -> bool:
    return ("计划" in text or "安排随访" in text) and (
        "生成" in text or "制定" in text or "安排" in text or _extract_disease(text) is not None
    )


def _is_record_intent(text: str) -> bool:
    return any(k in text for k in ["录入", "登记", "记录结果", "写记录", "记录一下"])


def plan_steps(user: dict, message: str, context: dict) -> List[Tuple[str, dict]]:
    """根据一句话决定工具序列；第一道永远是医疗红线检查。"""
    text = (message or "").strip()
    steps: List[Tuple[str, dict]] = [("redline_check", {"question": text})]

    followup_id = _FOLLOWUP_ID.search(text)
    if followup_id and _is_record_intent(text):
        steps.append(("record_draft", {"followup_id": followup_id.group(0)}))
    elif followup_id:
        steps.append(("followup_query", {"followup_id": followup_id.group(0)}))
    elif _is_followup_list_intent(text):
        steps.append(("followup_list", {"limit": 5}))
    elif _is_stats_intent(text):
        steps.append(("stats_query", {}))
    elif _is_plan_intent(text):
        disease = _extract_disease(text) or context.get("disease")
        discharge_date = _extract_date(text) or context.get("discharge_date")
        steps.append(("plan_build", {"disease": disease, "discharge_date": discharge_date}))
    elif _in_domain(text):
        steps.append(("kb_search", {"question": text}))
    else:
        steps.append(("escalate", {"reason": "out_of_scope",
                                   "message": "该问题不在出院随访与慢病管理服务范围内，无法回答。已转人工：" + HUMAN_CONTACT}))
    return steps


# ---------- 执行循环 ----------
def _terminal(observation: dict) -> bool:
    if observation.get("need_human"):
        return True
    if observation.get("ok") is False and observation.get("reason") in (
        "permission_denied", "not_found", "out_of_scope",
    ):
        return True
    return False


def _compose(user: dict, message: str, observations: List[Tuple[str, dict]]) -> dict:
    """把工具观测组织成最终答案。"""
    sources: List[dict] = []
    need_human = False
    reason = ""
    parts: List[str] = []
    data: Dict[str, Any] = {}

    for tool, obs in observations:
        if tool == "redline_check":
            if obs.get("hit"):
                need_human = True
                reason = "medical_safety"
                parts.append(obs["message"])
            continue

        if tool == "kb_search":
            parts.append(obs.get("answer", ""))
            sources = obs.get("sources", [])
            need_human = obs.get("need_human", False)
            reason = obs.get("reason", "")
            data["confidence"] = obs.get("confidence")
            data["kg_facts"] = obs.get("kg_facts", [])
        elif tool == "followup_query":
            if obs.get("ok"):
                parts.append(
                    "随访单 %s：病种 %s，状态 %s，计划随访日 %s，已有记录 %d 条。"
                    % (obs["followup_id"], obs["disease"], obs["status"],
                       obs["plan_due"], obs["record_count"])
                )
                data.update(obs)
            else:
                need_human = True
                reason = obs.get("reason", "query_failed")
                parts.append(obs.get("message", "查询失败"))
        elif tool == "followup_list":
            parts.append("你当前可见 %d 条随访任务。" % obs.get("count", 0))
            if obs.get("items"):
                parts.append("；".join(
                    "%s %s %s" % (i["followup_id"], i["disease"], i["status"])
                    for i in obs["items"]
                ))
            data.update(obs)
        elif tool == "plan_build":
            if obs.get("ok"):
                plan = obs["plan"]
                dates = "、".join(
                    "%s（%s）" % (p["due_date"], p["type"]) for p in plan["plan"]
                )
                parts.append(
                    "已生成 %s 随访计划：风险 %s，随访日 %s。%s"
                    % (plan["disease"], plan["risk_level"], dates,
                       "病种不在目录内，已按常规处理，请人工确认。" if plan["needs_review"] else "")
                )
                data.update(plan)
            else:
                need_human = True
                reason = obs.get("reason", "plan_failed")
                parts.append(obs.get("message", "计划生成失败"))
        elif tool == "stats_query":
            if obs.get("ok"):
                parts.append(
                    "%s 完成率 %.1f%%（完成 %d / 应随访 %d）。口径：%s"
                    % (obs["scope"], obs["completion_rate"], obs["completed"],
                       obs["total"], obs["definition"])
                )
                data.update(obs)
            else:
                need_human = True
                reason = obs.get("reason", "stats_failed")
                parts.append(obs.get("message", "统计查询失败"))
        elif tool == "record_draft":
            if obs.get("ok"):
                parts.append(obs["message"])
                data["draft"] = obs["draft"]
            else:
                need_human = True
                reason = obs.get("reason", "draft_failed")
                parts.append(obs.get("message", "草稿生成失败"))
        elif tool == "escalate":
            need_human = True
            reason = obs.get("reason", "manual")
            parts.append(obs.get("message", "已转人工"))

    answer = "\n".join([p for p in parts if p]).strip()
    if not answer:
        answer = "未能理解该问题，已转人工：" + HUMAN_CONTACT
        need_human = True
        reason = reason or "unresolved"

    return {
        "answer": answer,
        "sources": sources,
        "need_human": need_human,
        "reason": reason,
        "data": data,
        "disclaimer": "以上内容来自院内资料与系统记录，不替代医生诊疗意见；症状加重请及时就医。",
    }


def _remember(session_id: str, message: str, response: dict, context: dict) -> None:
    with _LOCK:
        session = SESSIONS.setdefault(session_id, {"turns": [], "context": {}})
        session["turns"].append({
            "at": _now(),
            "user": message,
            "assistant": response["answer"][:200],
            "run_id": response["run_id"],
            "need_human": response["need_human"],
        })
        session["turns"] = session["turns"][-MAX_TURNS:]
        for key in ("disease", "discharge_date", "followup_id"):
            if context.get(key):
                session["context"][key] = context[key]


def _merge_context(session_id: str, context: Optional[dict]) -> dict:
    with _LOCK:
        session = SESSIONS.get(session_id, {"turns": [], "context": {}})
        merged = dict(session.get("context", {}))
    merged.update({k: v for k, v in (context or {}).items() if v})
    return merged


def _precheck(message: str) -> str:
    """LLM 之前的硬闸门：涉药与域外问题不交给模型。"""
    for word in MED_GUARD:
        if word in message:
            return "medical_safety"
    if not _in_domain(message):
        return "out_of_scope"
    return ""


def _finalize(user: dict, message: str, session_id: str, trace: dict,
              response: dict, merged_context: dict) -> dict:
    """两条执行路径共用的收尾：补元数据、存轨迹、写会话记忆与审计。"""
    response.update({
        "run_id": trace["run_id"],
        "session_id": session_id,
        "tool_calls": trace["tool_calls"],
        "engine": trace.get("engine", "rule"),
        "model": trace.get("model", ""),
        "llm_calls": trace.get("llm_calls", 0),
    })
    trace["answer"] = {
        "text": response["answer"],
        "need_human": response["need_human"],
        "reason": response["reason"],
        "sources": response["sources"],
    }
    trace["steps"].append({"step": len(trace["steps"]) + 1, "phase": "answer",
                           "answer": trace["answer"], "at": _now()})

    with _LOCK:
        TRACES[trace["run_id"]] = trace
        if len(TRACES) > MAX_TRACES:
            for old in list(TRACES.keys())[:len(TRACES) - MAX_TRACES]:
                TRACES.pop(old, None)

    _remember(session_id, message, response, merged_context)
    audit.log(
        user["username"], "agent_chat", message[:30],
        "need_human" if response["need_human"] else "answered",
        "run_id=%s engine=%s tool_calls=%d llm_calls=%d reason=%s" % (
            trace["run_id"], trace.get("engine"), trace["tool_calls"],
            trace.get("llm_calls", 0), response["reason"]),
    )
    return response


# ---------- 规则引擎路径（默认 / 降级）----------
def _run_rule(user: dict, message: str, session_id: str, context: Optional[dict],
              engine: str = "rule", llm_error: str = "") -> dict:
    """规则引擎：plan → act/observe（多次）→ answer。"""
    message = (message or "").strip()
    session_id = session_id or ("sess-" + uuid.uuid4().hex[:8])
    merged_context = _merge_context(session_id, context)

    run_id = "run-" + uuid.uuid4().hex[:10]
    steps = plan_steps(user, message, merged_context)
    trace: dict = {
        "run_id": run_id,
        "session_id": session_id,
        "user": user["username"],
        "role": user["role"],
        "message": message,
        "created_at": _now(),
        "max_steps": MAX_STEPS,
        "engine": engine,
        "model": "",
        "llm_calls": 0,
        "llm_error": llm_error,
        "plan": [
            {"step": i + 1, "tool": tool, "why": TOOL_DOCS.get(tool, "")}
            for i, (tool, _) in enumerate(steps)
        ],
        "steps": [],
        "answer": None,
        "tool_calls": 0,
    }

    observations: List[Tuple[str, dict]] = []
    for index, (tool, args) in enumerate(steps[:MAX_STEPS], start=1):
        handler = TOOLS.get(tool)
        observation = handler(user, args) if handler else {
            "ok": False, "reason": "unknown_tool", "message": "未知工具 %s" % tool}
        trace["tool_calls"] += 1
        trace["steps"].append({
            "step": index, "phase": "act", "tool": tool, "input": args,
            "at": _now(),
        })
        trace["steps"].append({
            "step": index, "phase": "observe", "tool": tool,
            "observation": observation, "at": _now(),
        })
        observations.append((tool, observation))
        if tool == "redline_check" and observation.get("hit"):
            break
        if _terminal(observation):
            break

    # 步数上限保护：跑满 MAX_STEPS 仍未得到终态时降级转人工
    if len(observations) >= MAX_STEPS and observations and not _terminal(observations[-1][1]):
        observations.append(("escalate", _tool_escalate(
            user, {"reason": "max_steps", "message": "步骤达到上限，已转人工：" + HUMAN_CONTACT})))

    response = _compose(user, message, observations)
    return _finalize(user, message, session_id, trace, response, merged_context)


# ---------- LLM 路径（真实模型 + 工具调用闭环）----------
def _run_llm(user: dict, message: str, session_id: str, context: Optional[dict]) -> dict:
    """让模型在工具白名单内自主规划；任何调用失败抛 LLMError 由上层降级。"""
    message = (message or "").strip()
    merged_context = _merge_context(session_id, context)
    run_id = "run-" + uuid.uuid4().hex[:10]
    model = llm.model_name()

    history: List[dict] = []
    with _LOCK:
        turns = list(SESSIONS.get(session_id, {}).get("turns", []))[-4:]
    for turn in turns:
        history.append({"role": "user", "content": turn["user"]})
        history.append({"role": "assistant", "content": turn["assistant"]})
    messages: List[dict] = [{"role": "system", "content": prompts.SYSTEM_PROMPT}]
    messages.extend(history)
    messages.append({"role": "user", "content": message})

    trace: dict = {
        "run_id": run_id,
        "session_id": session_id,
        "user": user["username"],
        "role": user["role"],
        "message": message,
        "created_at": _now(),
        "max_steps": MAX_STEPS,
        "engine": "llm",
        "model": model,
        "llm_calls": 0,
        "plan": [{"step": 1, "tool": "llm.plan",
                  "why": "模型依据系统提示词与工具清单自主规划"}],
        "steps": [],
        "answer": None,
        "tool_calls": 0,
    }

    observations: List[Tuple[str, dict]] = []
    final_text = ""
    terminal = False
    for step in range(1, MAX_STEPS + 1):
        reply = llm.chat(messages, prompts.TOOL_SCHEMAS)
        trace["llm_calls"] += 1
        calls = reply.get("tool_calls") or []
        trace["steps"].append({
            "step": step, "phase": "act", "tool": "llm.chat",
            "input": {"messages": len(messages), "model": reply.get("model")},
            "at": _now(),
        })
        trace["steps"].append({
            "step": step, "phase": "observe", "tool": "llm.chat",
            "observation": {
                "content": (reply.get("content") or "")[:300],
                "tool_calls": [c.get("function", {}).get("name") for c in calls],
                "elapsed_ms": reply.get("elapsed_ms"),
            },
            "at": _now(),
        })

        if not calls:
            final_text = (reply.get("content") or "").strip()
            break

        messages.append({
            "role": "assistant",
            "content": reply.get("content") or "",
            "tool_calls": calls,
        })
        for call in calls[:2]:
            function = call.get("function") or {}
            name = function.get("name", "")
            try:
                args = json.loads(function.get("arguments") or "{}")
            except (TypeError, ValueError):
                args = {}
            handler = TOOLS.get(name)
            observation = handler(user, args) if handler else {
                "ok": False, "reason": "unknown_tool", "message": "未知工具 %s" % name}
            trace["tool_calls"] += 1
            observations.append((name, observation))
            messages.append({
                "role": "tool",
                "tool_call_id": call.get("id", "call-%d" % step),
                "name": name,
                "content": json.dumps(observation, ensure_ascii=False)[:2000],
            })
            trace["steps"].append({
                "step": step, "phase": "act", "tool": name, "input": args, "at": _now(),
            })
            trace["steps"].append({
                "step": step, "phase": "observe", "tool": name,
                "observation": observation, "at": _now(),
            })
            if _terminal(observation) or (name == "redline_check" and observation.get("hit")):
                terminal = True
                break
        if terminal:
            break

    response = _compose(user, message, observations)
    if final_text:
        response["answer"] = final_text
        if "不替代医生" not in final_text:
            response["answer"] = final_text + "\n\n" + response["disclaimer"]

    # 接地保护：既没有出处也没有业务数据时，不允许模型"空口回答"
    if not response["sources"] and not response["data"] and not response["need_human"]:
        response["need_human"] = True
        response["reason"] = "ungrounded"
        response["answer"] = (response["answer"] + "\n\n未检索到可引用的院内依据，已转人工："
                              + HUMAN_CONTACT).strip()

    if "转人工" in response["answer"] and not response["need_human"]:
        response["need_human"] = True
        response["reason"] = response["reason"] or "llm_escalate"

    return _finalize(user, message, session_id, trace, response, merged_context)


def _run_empty(user: dict, session_id: str, context: Optional[dict]) -> dict:
    """空输入直接提示补充问题，不进入检索/模型，也不转人工（避免产生无意义工单）。"""
    merged_context = _merge_context(session_id, context)
    trace = {
        "run_id": "run-" + uuid.uuid4().hex[:10],
        "session_id": session_id,
        "user": user["username"],
        "role": user["role"],
        "message": "",
        "created_at": _now(),
        "max_steps": MAX_STEPS,
        "engine": "rule",
        "model": "",
        "llm_calls": 0,
        "llm_error": "",
        "plan": [{"step": 1, "tool": "intent_check", "why": "校验输入是否为空"}],
        "steps": [],
        "answer": None,
        "tool_calls": 1,
    }
    trace["steps"].append({"step": 1, "phase": "act", "tool": "intent_check",
                           "input": {"message": ""}, "at": _now()})
    trace["steps"].append({"step": 1, "phase": "observe", "tool": "intent_check",
                           "observation": {"ok": False, "reason": "empty_input"},
                           "at": _now()})
    response = {
        "answer": "没有收到具体问题。请补充要咨询的内容，例如："
                  "“心力衰竭患者出院后多久复查？”“我的随访任务有哪些？”“随访完成率怎么算？”。",
        "sources": [],
        "need_human": False,
        "reason": "empty_input",
        "data": {},
    }
    return _finalize(user, "", session_id, trace, response, merged_context)


def run(user: dict, message: str, session_id: Optional[str] = None,
        context: Optional[dict] = None) -> dict:
    """统一入口：配置了 LLM 且问题在域内走模型；否则/失败时走规则引擎。"""
    message = (message or "").strip()
    session_id = session_id or ("sess-" + uuid.uuid4().hex[:8])
    if not message:
        return _run_empty(user, session_id, context)
    if llm.is_enabled() and not _precheck(message):
        try:
            return _run_llm(user, message, session_id, context)
        except llm.LLMError as exc:
            return _run_rule(user, message, session_id, context,
                             engine="rule-fallback", llm_error=str(exc))
    return _run_rule(user, message, session_id, context)


def get_trace(run_id: str) -> Optional[dict]:
    with _LOCK:
        return TRACES.get(run_id)


def get_session(session_id: str) -> Optional[dict]:
    with _LOCK:
        session = SESSIONS.get(session_id)
        return dict(session) if session else None

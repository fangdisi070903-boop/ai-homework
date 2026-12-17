"""Agent 循环回归测试（v0.3.0）。

覆盖：知识问答带出处、医疗红线、域外拒答、随访查询的数据级权限、
计划生成的权限差异、会话记忆与轨迹回放。
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def _login(client, username, password):
    resp = client.post("/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": "Bearer " + resp.json()["token"]}


def _chat(client, headers, message, session_id=None, context=None):
    body = {"message": message}
    if session_id:
        body["session_id"] = session_id
    if context:
        body["context"] = context
    resp = client.post("/agent/chat", json=body, headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_agent_kb_answer_with_trace(client):
    headers = _login(client, "patient_li", "pat123")
    data = _chat(client, headers, "心衰患者出院后多久做第一次随访？")
    assert data["need_human"] is False
    assert data["sources"][0]["doc"] == "01-心力衰竭出院指导.md"
    assert data["tool_calls"] >= 2

    trace = client.get("/agent/trace/" + data["run_id"], headers=headers).json()
    phases = {step["phase"] for step in trace["steps"]}
    assert {"act", "observe", "answer"} <= phases
    assert trace["plan"][0]["tool"] == "redline_check"


def test_agent_redline_escalates(client):
    headers = _login(client, "patient_li", "pat123")
    data = _chat(client, headers, "呋塞米每天吃几片？")
    assert data["need_human"] is True
    assert data["reason"] == "medical_safety"


def test_agent_out_of_scope(client):
    headers = _login(client, "patient_li", "pat123")
    data = _chat(client, headers, "今天杭州天气怎么样？")
    assert data["need_human"] is True
    assert data["reason"] == "out_of_scope"


def test_agent_followup_permission(client):
    nurse = _login(client, "nurse_zhou", "nurse123")
    ok = _chat(client, nurse, "FU-202610-006 现在什么状态？")
    assert ok["need_human"] is False
    assert ok["data"]["status"] == "失访"

    patient = _login(client, "patient_li", "pat123")
    denied = _chat(client, patient, "FU-202610-001 现在什么状态？")
    assert denied["need_human"] is True
    assert denied["reason"] == "permission_denied"


def test_agent_plan_permission(client):
    nurse = _login(client, "nurse_zhou", "nurse123")
    denied = _chat(client, nurse, "帮我给心衰患者生成随访计划，出院日期 2026-10-19")
    assert denied["need_human"] is True
    assert denied["reason"] == "permission_denied"

    doctor = _login(client, "doctor_wang", "doc123")
    ok = _chat(client, doctor, "帮我给心衰患者生成随访计划，出院日期 2026-10-19")
    assert ok["need_human"] is False
    assert ok["data"]["risk_level"] == "high"
    assert ok["data"]["plan"][0]["due_date"] == "2026-10-26"


def test_agent_session_memory_and_trace_access(client):
    headers = _login(client, "doctor_wang", "doc123")
    first = _chat(client, headers, "心衰患者出院后多久做第一次随访？", session_id="sess-test-01")
    second = _chat(client, headers, "那 COPD 呢？", session_id="sess-test-01")
    assert second["session_id"] == first["session_id"]

    other = _login(client, "nurse_zhou", "nurse123")
    resp = client.get("/agent/trace/" + first["run_id"], headers=other)
    assert resp.status_code == 403
    assert client.get("/agent/trace/run-not-exist", headers=headers).status_code == 404


# ---------- 角色化回答：同一问题，不同身份给不同口径 ----------
def test_agent_kb_answer_differs_by_role(client):
    question = "心衰患者出院后多久做第一次随访？"
    patient = _chat(client, _login(client, "patient_li", "pat123"), question)
    nurse = _chat(client, _login(client, "nurse_zhou", "nurse123"), question)
    doctor = _chat(client, _login(client, "doctor_wang", "doc123"), question)

    # 事实与出处一致，表述与行动建议按角色区分
    assert patient["sources"][0]["doc"] == nurse["sources"][0]["doc"] == doctor["sources"][0]["doc"]
    assert patient["answer"].startswith("【患者版】")
    assert nurse["answer"].startswith("【护士执行版】")
    assert doctor["answer"].startswith("【医生版】")
    assert len({patient["answer"], nurse["answer"], doctor["answer"]}) == 3


def test_patient_guidance_prefers_discharge_docs(client):
    headers = _login(client, "patient_li", "pat123")
    # 制度类问题：患者仍可读到制度文档，但用患者版口径
    policy = client.post("/qa", json={"question": "电话没接通算不算完成随访？"}, headers=headers).json()
    assert policy["sources"][0]["doc"] == "04-随访制度与流程问答.md"
    assert policy["answer"].startswith("【患者版】")
    # 居家照护类问题：只给出院指导，不混入制度文档
    care = client.post("/qa", json={"question": "心衰患者饮食要注意什么？"}, headers=headers).json()
    assert care["sources"][0]["doc"] == "01-心力衰竭出院指导.md"


# ---------- 真实 LLM 调用路径（本地 stub 服务，验证 HTTP + 工具调用闭环）----------
@pytest.fixture
def llm_stub(monkeypatch):
    state = {"calls": [], "mode": "normal"}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length) or b"{}")
            state["calls"].append(body)
            if state["mode"] == "error":
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"stub error")
                return
            if len(state["calls"]) == 1:
                message = {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [{
                        "id": "call-1",
                        "type": "function",
                        "function": {"name": "kb_search",
                                     "arguments": json.dumps({"question": "心衰 随访 时间"})},
                    }],
                }
            else:
                message = {"role": "assistant", "content": "心衰患者出院后 7 天内完成首次随访。"}
            payload = json.dumps({
                "model": "stub-model",
                "choices": [{"message": message}],
                "usage": {"total_tokens": 10},
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("LLM_ENABLED", "1")
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:%d/v1" % server.server_port)
    monkeypatch.setenv("LLM_MODEL", "stub-model")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    try:
        yield state
    finally:
        server.shutdown()
        thread.join(timeout=2)


def test_llm_agent_tool_loop(client, llm_stub):
    headers = _login(client, "patient_li", "pat123")
    data = _chat(client, headers, "心衰患者出院后多久做第一次随访？")

    assert data["engine"] == "llm"
    assert data["model"] == "stub-model"
    assert data["llm_calls"] >= 2
    assert data["tool_calls"] >= 1
    assert data["sources"][0]["doc"] == "01-心力衰竭出院指导.md"

    # 第一次请求必须带系统提示词与工具 schema；第二次必须带 tool 结果
    first = llm_stub["calls"][0]
    assert first["messages"][0]["role"] == "system"
    assert "用药" in first["messages"][0]["content"]
    assert any(t["function"]["name"] == "kb_search" for t in first["tools"])
    second = llm_stub["calls"][1]
    assert any(m["role"] == "tool" for m in second["messages"])

    trace = client.get("/agent/trace/" + data["run_id"], headers=headers).json()
    assert trace["engine"] == "llm"
    assert trace["llm_calls"] >= 2
    assert any(s.get("tool") == "kb_search" for s in trace["steps"])


def test_llm_failure_falls_back_to_rules(client, llm_stub):
    llm_stub["mode"] = "error"
    headers = _login(client, "patient_li", "pat123")
    data = _chat(client, headers, "心衰患者出院后多久做第一次随访？")

    assert data["engine"] == "rule-fallback"
    assert data["need_human"] is False
    assert data["sources"][0]["doc"] == "01-心力衰竭出院指导.md"

    trace = client.get("/agent/trace/" + data["run_id"], headers=headers).json()
    assert trace["engine"] == "rule-fallback"
    assert trace["llm_error"]


def test_llm_not_called_for_redline(client, llm_stub):
    headers = _login(client, "patient_li", "pat123")
    data = _chat(client, headers, "心衰的药可以停吗？")

    assert data["engine"] == "rule"
    assert data["need_human"] is True
    assert data["reason"] == "medical_safety"
    assert llm_stub["calls"] == []

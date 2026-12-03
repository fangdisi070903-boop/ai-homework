"""Agent 循环回归测试（v0.3.0）。

覆盖：知识问答带出处、医疗红线、域外拒答、随访查询的数据级权限、
计划生成的权限差异、会话记忆与轨迹回放。
"""
import os
import sys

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

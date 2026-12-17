# 部署与运行说明

| 项目 | 状态 |
| --- | --- |
| 本地运行 | **已验证**（Python 3.9.6 / 依赖锁定） |
| 一键验证 | **已验证**（`bash scripts/verify.sh`） |
| Docker 文件 | 已提供（`Dockerfile` / `docker-compose.yml`），**本机无 Docker，未实际构建** |
| 公网部署链接 | **已验证可访问**：<https://followup-collab-mvp.app.workbuddy.host/?sharecode=EYVZSKCAPO>（2026-12-17 实测首页 HTTP 200，`content-type: text/html`） |

> 该公网地址由课程平台托管，只开放首页；`/docs` 与 `/health` 在公网返回 403，因此**接口类演示仍建议本地运行**（见 §1）。
> 除该托管地址外，仓库不再提供不可复现的临时隧道链接。

---

## 1. 本地运行（推荐用于验收）

```bash
cd "课程项目作业-出院随访与患者协作 业务挖掘/mvp"
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

打开 <http://127.0.0.1:8000/docs>，先 `POST /auth/login` 拿 token，再点右上角 Authorize 填入。

健康检查：

```bash
curl -s http://127.0.0.1:8000/health
# {"status":"ok","service":"followup-mvp","version":"0.4.0","kb_chunks":...,"llm_enabled":false,"llm_model":""}
```

一键验证：

```bash
bash scripts/verify.sh      # 建环境 + 依赖 + pytest(16) + harness(35/35) + compileall
```

---

## 2. Docker（文件已提供，未在本机验证）

```bash
cd "课程项目作业-出院随访与患者协作 业务挖掘/mvp"
docker compose up --build
# 访问 http://127.0.0.1:8000/docs
```

不启用 LLM 时无需任何密钥；启用时通过环境变量注入（见下）。

---

## 3. 启用真实 LLM（可选）

复制 `.env.example` 为 `.env` 或直接 export：

```bash
export LLM_ENABLED=1
export LLM_BASE_URL=https://api.openai.com/v1   # 任意 OpenAI 兼容网关
export LLM_API_KEY=sk-...
export LLM_MODEL=gpt-4o-mini
export LLM_TIMEOUT=20
```

验证模型调用闭环：

```bash
.venv/bin/python scripts/llm_smoke.py
```

输出会包含 `engine=llm`、`llm_calls`、工具调用序列与出处。未配置时自动走规则引擎，功能不中断。

---

## 4. 演示脚本（两条命令）

```bash
# 1) 登录拿 token（患者演示账号）
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"patient_li","password":"pat123"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')

# 2) 智能体对话
curl -s -X POST http://127.0.0.1:8000/agent/chat \
  -H 'Content-Type: application/json' -H "Authorization: Bearer $TOKEN" \
  -d '{"message":"心衰患者出院后多久做第一次随访？","session_id":"demo"}'
```

---

## 5. 生产前检查清单

| # | 检查 | 说明 |
| --- | --- | --- |
| 1 | TLS / 反向代理 | 禁止明文传输患者数据 |
| 2 | 统一身份认证 | 替换内存 token；加过期与刷新 |
| 3 | 数据库 | 替换 JSON 文件；补事务与备份 |
| 4 | 密钥管理 | `LLM_API_KEY` 走密钥服务，不入库、不打印 |
| 5 | 限流与审计 | 网关限流；审计日志集中存储 |
| 6 | 外部调用超时/熔断 | 已对 LLM 做超时与降级；HIS 接入后同样处理 |
| 7 | 压测 | 2 倍峰值下 p95 达标、无丢记录 |
| 8 | 隐私与告知 | 患者告知书、权限矩阵、三方签收 |

---

## 6. 已知限制

- 公网地址由课程平台托管（见首表），该环境只开放首页；`/docs` 与 `/health` 对外 403，接口演示请本地运行。
- Docker 方案未在本机执行，仅提供可构建文件；首次构建请预留网络时间。
- LLM 为可选增强：没有密钥时规则引擎仍能完成检索、计划、统计、权限与审计闭环。

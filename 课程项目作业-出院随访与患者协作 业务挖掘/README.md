# 课程项目作业 · 出院随访与患者协作 业务挖掘

| 项目 | 内容 |
| --- | --- |
| 课程 | AI 开源课程 · FDE（Forward Deployed Engineer）九阶段实训 |
| 训练项目 | 出院随访与患者协作（医疗 · 清禾综合医院） |
| 作业人 | 方帝斯 |
| 学号 | f25011202 |
| 班级 | f250117 |
| 提交内容 | 业务挖掘 → 现场调研 → 需求定义 三阶段文档 + 4 份项目原有资料 + 可运行 MVP |

> 声明：本项目为课程模拟训练，医院、人物、数据均为虚构；患者一律以 `MRN` 编号标识，不含任何真实患者信息。

> **快速导航**：先用 [00-作业总览与评分对照.md](00-作业总览与评分对照.md) 定位"每项要求落在哪个文件"；阶段 04/05/06 的完整内容见 [05-方案设计与测试评估.md](05-方案设计与测试评估.md)；商业论证、架构、迭代、试点交接见 [01A](01A-商业论证与价值模型.md)、[05A](05A-架构设计说明书.md)、[06](06-迭代记录与版本说明.md)、[07](07-试点交接与运营手册.md)。

---

## 1. 老师要求的完成情况

| 老师黑板要求 | 本仓库对应产出 | 状态 |
| --- | --- | --- |
| 1 业务挖掘.md | [01-业务挖掘.md](01-业务挖掘.md)：业务机会、现状基线、立项与决策链 | 完成 |
| 2 调研记录.md | [02-调研记录.md](02-调研记录.md)：六角色访谈、矛盾点、证据台账 | 完成 |
| 　· JSON | [data/interviews.json](data/interviews.json)：结构化访谈记录 | 完成 |
| 　· CSV | [data/interviews.csv](data/interviews.csv)：访谈记录表格 | 完成 |
| 3 现场调研分析.md | [03-现场调研分析.md](03-现场调研分析.md)：流程图、四来源收敛、需求与验收 | 完成 |
| 4 项目原有资料（4 份） | [04-项目原有资料](04-项目原有资料)：制度、出院指导单、随访导出样例、统计报表 | 完成 |
| MVP 1 FastAPI | `mvp/app/`：FastAPI 服务（13 个接口） | 完成 |
| MVP 2 Harness | `mvp/harness/`：35 条评估用例，自动出报告 | 完成 |
| MVP 3 知识库 RAG + LLM Wiki（知识图谱） | `mvp/app/rag.py` + `mvp/data/knowledge_base` + `mvp/data/kg_triples.csv` | 完成 |
| MVP 4 权限：管理员(SaaS) / 用户(分层) | `mvp/app/auth.py`：管理员 / 医生 / 随访护士 / 患者四级 | 完成 |
| MVP 5 智能体 | `mvp/app/agent.py` + `mvp/app/llm.py` + `mvp/app/prompts.py`：plan→act→observe→answer、8 工具、轨迹回放、规则 / LLM 双引擎 | 完成 |

---

## 2. 目录结构

```text
课程项目作业-出院随访与患者协作 业务挖掘/
├── README.md                        本文件（作业说明 + 运行方法 + 评估结果）
├── 00-作业总览与评分对照.md         老师要求 / 课件 27 项任务 → 文件与证据索引
├── 01-业务挖掘.md                   STAGE 01：业务机会 / 现状基线 / 立项决策链
├── 01A-商业论证与价值模型.md        不作为成本 / KPI 树 / 收益公式 / RACI / 替代方案
├── 02-调研记录.md                   STAGE 02-1：六角色访谈记录
├── 03-现场调研分析.md               STAGE 02-2/02-3 + STAGE 03：流程还原 / 四来源收敛 / 需求与验收
├── 04-项目原有资料/                 项目现场拿到的 4 份原始资料
│   ├── README.md                    资料清单、交叉核实关系与局限
│   ├── 01-出院指导单（心内科心衰）.md
│   ├── 02-出院随访管理制度V2.3.md
│   ├── 03-随访记录导出样例（脱敏）.csv
│   └── 04-2025年Q3出院与30天再入院统计.csv
├── 05-方案设计与测试评估.md         STAGE 04/05/06：方案比较 / 权限矩阵 / ROI / 异常审计 / 测试结论
├── 05A-架构设计说明书.md            C4 / 时序 / 6 条 ADR / NFR / 容量 / 故障 / STRIDE
├── 06-迭代记录与版本说明.md         版本时间线 / 指标对比 / 缺陷闭环 / CHANGELOG / 回滚
├── 07-试点交接与运营手册.md         就绪清单 / 交接清单 / Runbook / 30-60-90 / 验收表
├── data/
│   ├── interviews.json              访谈记录（结构化）
│   └── interviews.csv               访谈记录（表格）
└── mvp/                             最小可运行闭环
    ├── requirements.txt
    ├── Makefile                      make test / eval / verify / reset / llm-smoke
    ├── .env.example                 LLM 配置样例（默认关闭，规则引擎兜底）
    ├── Dockerfile / docker-compose.yml  容器化部署（本机未验证构建）
    ├── DEPLOY.md                    本地 / Docker / LLM 配置 / 演示命令 / 已知限制
    ├── app/
    │   ├── main.py                  FastAPI 路由（13 接口）
    │   ├── agent.py                 智能体循环（规则 / LLM 双引擎，plan→act→observe→answer）
    │   ├── llm.py                   OpenAI 兼容 /chat/completions 客户端（超时 + 失败降级）
    │   ├── prompts.py               系统提示词 + 8 个工具 schema
    │   ├── auth.py                  权限分层（REQ-05）
    │   ├── rules.py                 随访分层规则（REQ-01）
    │   ├── rag.py                   知识库检索 + 知识图谱（REQ-03）
    │   ├── store.py                 JSON 存储
    │   └── audit.py                 审计日志（REQ-06）
    ├── scripts/
    │   ├── verify.sh                一键验证（建环境 + pytest + harness + compileall）
    │   ├── llm_smoke.py             配置 LLM 后跑一次真实调用闭环
    │   └── reset_data.py            恢复种子数据、清空本地审计
    ├── data/
    │   ├── users.json               演示账号
    │   ├── followups.json           随访任务种子数据（12 条）
    │   ├── knowledge_base/          知识库（4 份院内资料）
    │   └── kg_triples.csv           知识图谱三元组（21 条）
    ├── harness/
    │   ├── cases.json               评估集（检索/边界/权限/规则/统计/幂等/异常/智能体）
    │   ├── run_eval.py              评估执行器
    │   └── report.json              最近一次评估结果（已入库，作为阶段 06 证据）
    └── tests/
        ├── test_api.py              接口回归测试
        └── test_agent.py            智能体回归测试
```

---

## 3. 三份文档的核心结论

### 01 业务挖掘

- **触发事件**：心衰患者出院 9 天再入院，随访系统显示"已随访（未接通）"，家属称未被告知需每日称体重。
- **现状基线**：月出院 2 650 人次，应随访 1 930 人次，随访完成率 72.4%（质控口径），30 天再入院率 8.7%（心衰 18.3%）。
- **立项结论**：医务部批 3 个月试点、8 万元预算、心内科 + 呼吸内科两个科室；数据脱敏只读。
- **决策链**：提出（李慧敏）→ 审定（王振国立）→ 合规（孙倩）→ 技术（何嘉）；业务或合规任一方可叫停。

### 02 调研记录

- 6 位角色、285 分钟，含 3 例现场跟访计时；每位都记录了"最近一单"的时间线。
- 5 个矛盾点，其中 3 个已现场裁定（随访完成定义、完成率口径、再入院率口径），2 个保留待核实（出院宣教是否执行、号码完整性）。
- 18 条证据编号，均在后续文档中被引用。

### 03 现场调研分析

- 现状流程 13 步，**主动脉塞点：未接通即标记"已随访"**——异常没有出口。
- 四来源（Buyer / Brief / Industry / Operator）收敛到同一瓶颈：随访"完成"没有可信定义与记录。
- 7 个问题按"损失 × 频率 × 可解决性"排序，选出 P-01/P-02/P-03 作为本轮优先。
- 6 条需求（REQ-01～06）带追溯矩阵、排除范围、人工控制点与可测验收阈值。

---

## 4. MVP 说明（对应老师第 4 条要求）

### 4.1 FastAPI

13 个接口，覆盖随访计划、记录、统计、问答、智能体、管理与审计。

| 方法 | 路径 | 说明 | 权限 |
| --- | --- | --- | --- |
| POST | `/auth/login` | 登录换 token | 公开 |
| GET | `/me` | 当前用户与权限点 | 登录 |
| GET | `/followups` | 随访任务列表（按角色收敛） | 全部角色 |
| GET | `/followups/{id}` | 任务详情 | 数据级鉴权 |
| POST | `/followups/plan` | 按病种生成随访计划 | 医生 / 管理员 |
| POST | `/followups/{id}/records` | 录入随访结果（幂等） | 护士 / 医生 / 管理员 |
| GET | `/stats/completion` | 随访完成率（单一质控口径） | 医生 / 护士 / 管理员 |
| POST | `/qa` | 患者问答（带出处 / 转人工） | 全部角色 |
| POST | `/agent/chat` | 智能体对话（plan→act→observe→answer） | 全部角色 |
| GET | `/agent/trace/{run_id}` | 回放智能体运行轨迹 | 本人 / 管理员 |
| GET | `/admin/users` | 用户清单 | 仅管理员 |
| GET | `/admin/audit` | 审计日志 | 仅管理员 |
| GET | `/health` | 健康检查 | 公开 |

### 4.2 知识库 RAG + LLM Wiki（知识图谱）

- **知识库**：4 份院内资料按二级标题切块，BM25 检索（中文单字 + 二元组分词）。
- **知识图谱**：21 条三元组（头实体 / 关系 / 尾实体 / 出处），用于查询扩展和事实补充（如"心衰 → 首次随访 → 出院后 7 天内"）。
- **出处与拒答**：每个回答返回 `sources`（文档 + 章节 + 得分）；命中用药红线或超出服务范围时返回 `need_human=true` 并给出人工联系方式。
- **病种过滤**：问题点名某病种时优先在该病种指导文档内检索，避免制度文档抢占。

### 4.3 权限分层

| 角色 | 可见范围 | 可做操作 |
| --- | --- | --- |
| 管理员（SaaS） | 全租户、全院 | 用户管理、审计查看、跨科室数据 |
| 医生 | 本科室 | 生成随访计划、录入记录、看本科室统计 |
| 随访护士 | 本科室 | 录入随访记录、看本科室统计 |
| 患者 | 仅本人 | 查看自己的随访任务、使用问答 |

数据级鉴权在 `auth.can_read_followup()` 中实现，越权返回 403 并写审计日志。

### 4.4 Harness

`mvp/harness/cases.json` 共 **35 条**用例，分八类：检索正确性（12）、边界与医疗红线（5）、权限（6）、分层规则（3）、统计口径（1）、幂等（1）、异常强制校验（1）、智能体（6）。逐条与 REQ 的映射见 [05 §8](05-方案设计与测试评估.md)。

### 4.5 智能体（v0.4.0：规则 + LLM 双引擎）

- **显式循环**：先规划工具序列，再逐个执行并记录观测，最后组织答案；最多 5 步，超限降级转人工。
- **8 个工具**：医疗红线检查、随访查询、任务列表、计划生成、统计、记录草稿、知识检索、转人工。
- **双引擎**：默认走确定性规则引擎（无需密钥即可复现）；配置 `LLM_ENABLED=1` + `LLM_BASE_URL` 后走 OpenAI 兼容 `/chat/completions` 的真实工具调用，`LLM_API_KEY` / `LLM_MODEL` 可选。
- **真实工具调用闭环**：模型返回 `tool_calls` → 服务端按白名单执行本地工具 → 以 `role=tool` 回填 → 最多 5 步后组织答案；答案无出处或无数据时标记 `need_human=true`。
- **安全边界**：红线检查永远第一步（命中即停，不调用 LLM）；随访查询复用数据级鉴权；`record_draft` 只出草稿不写库；LLM 异常 / 超时自动降级到规则引擎，`engine` 字段如实标注 `rule` / `llm` / `rule-fallback`。
- **可追溯**：每次运行返回 `run_id`，`GET /agent/trace/{run_id}` 可回放 `plan / act / observe / answer`，轨迹含 `engine` / `model` / `llm_calls`；会话记忆保留最近 8 轮。
- **权限**：轨迹仅本人或管理员可看，越权返回 403 并写审计。

配置示例：

```bash
export LLM_ENABLED=1
export LLM_BASE_URL=https://api.openai.com/v1   # 任意 OpenAI 兼容网关
export LLM_API_KEY=sk-...                       # 无鉴权网关可留空
export LLM_MODEL=gpt-4o-mini
.venv/bin/python scripts/llm_smoke.py           # 打印 engine / model / llm_calls / sources
```

示例：

```bash
curl -s -X POST http://127.0.0.1:8000/agent/chat \
  -H 'Content-Type: application/json' -H "Authorization: Bearer <token>" \
  -d '{"message":"心衰患者出院后多久做第一次随访？","session_id":"demo-1"}'
```

---

## 5. 运行方法

```bash
cd mvp

# 1) 建虚拟环境、装依赖
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2) 启动服务（http://127.0.0.1:8000/docs 可看交互式文档）
.venv/bin/uvicorn app.main:app --reload

# 3) 跑回归测试（16 条，含本地 HTTP stub 验证真实 LLM 调用与降级）
.venv/bin/python -m pytest -q

# 4) 跑 Harness 评估，生成 harness/report.json
.venv/bin/python harness/run_eval.py

# 5) 或一条命令跑完全部检查
bash scripts/verify.sh        # 等价于 make verify

# 6) 可选：配置 LLM_* 后跑一次真实模型闭环（详见 DEPLOY.md）
.venv/bin/python scripts/llm_smoke.py
```

Docker 与 LLM 配置、生产检查清单见 [mvp/DEPLOY.md](mvp/DEPLOY.md)；开源许可为 [MIT](../../LICENSE)。

### 5.1 演示账号

| 账号 | 密码 | 角色 | 科室 |
| --- | --- | --- | --- |
| `admin_qh` | `admin123` | 管理员（SaaS） | — |
| `doctor_wang` | `doc123` | 医生 | 心内科 |
| `nurse_zhou` | `nurse123` | 随访护士 | 心内科 |
| `patient_li` | `pat123` | 患者（MRN20260077） | 心内科 |

### 5.2 三步体验

```bash
# 登录拿 token
curl -s -X POST http://127.0.0.1:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"nurse_zhou","password":"nurse123"}'

# 患者视角看随访列表（只能看到自己那 1 条）
curl -s http://127.0.0.1:8000/followups -H "Authorization: Bearer <token>"

# 问知识库（带出处）；问用药剂量会被强制转人工
curl -s -X POST http://127.0.0.1:8000/qa \
  -H 'Content-Type: application/json' -H "Authorization: Bearer <token>" \
  -d '{"question":"心衰患者出院后多久做第一次随访？"}'
```

---

## 6. 评估结果（模拟验证）

以下结果来自 `mvp/harness/run_eval.py` 的实际运行（固定代码快照 + 固定评估集，可复现）：

| 类别 | 通过 / 总数 | 通过率 | 说明 |
| --- | --- | --- | --- |
| 检索正确性 | 12 / 12 | 100% | 库内问题均命中正确病种文档 |
| 边界与医疗红线 | 5 / 5 | 100% | 越界问题拒绝、用药问题 100% 转人工 |
| 权限 | 6 / 6 | 100% | 患者/跨科室越权全部 403 |
| 分层规则 | 3 / 3 | 100% | 高危 7 天、中危 14 天、未知病种待人工确认 |
| 统计口径 | 1 / 1 | 100% | 完成率与制度定义一致，且按角色收敛范围 |
| 幂等 | 1 / 1 | 100% | 同一 `request_id` 重复提交只落一条记录 |
| 异常强制校验 | 1 / 1 | 100% | 未接通未填后续动作被拒（400） |
| 智能体 | 6 / 6 | 100% | 问答带出处、红线/域外/越权转人工、计划权限、轨迹可回放 |
| **合计** | **35 / 35** | **100%** | 机器可读明细见 `mvp/harness/report.json` |

**验证类型必须如实标注**：以上属于 **模拟验证**（接口层，固定种子数据）。
**口径说明**：`/stats/completion` 基于 12 条演示任务（其中心内科 9 条）计算，用于验证"口径一致 + 角色范围 + 计算正确"，**不等于** 01 文档中全院 Q3 基线 72.4%，两者不可直接比较。
**pytest 16 条**：接口 13 条 + 智能体 3 条（LLM 工具调用闭环、LLM 失败降级、红线问题不调用 LLM），其中 LLM 用例通过本地 HTTP stub 验证真实请求报文，**不代表已调用外部商用模型**。
**未覆盖**：真实 HIS 只读接口联调、真实商用模型效果评估、真实用户 UAT（阶段 07/08 内容）。

---

## 7. 九阶段进度

| 阶段 | 状态 | 产出 |
| --- | --- | --- |
| 01 业务挖掘 | 完成 | 01-业务挖掘.md |
| 02 现场调研 | 完成 | 02-调研记录.md、03 前半部分 |
| 03 需求定义 | 完成 | 03-现场调研分析.md（需求与验收） |
| 04 方案设计 | 完成 | 05-方案设计与测试评估.md §2–§4（方案比较 / 权限矩阵 / ROI） |
| 05 构建集成 | 完成 | 05 §5–§7 + `mvp/app` 可运行闭环 |
| 06 测试评估 | 完成（模拟验证） | 05 §8–§10 + `mvp/harness/report.json`（35/35）+ 16 pytest |
| 07 客户试点 | 未开展 | 就绪清单、Runbook、验收表见 [07](07-试点交接与运营手册.md) |
| 08 上线交接 | 未开展 | 三方签收与交接清单见 [07 §2](07-试点交接与运营手册.md) |
| 09 运营迭代 | 未开展 | 30/60/90 指标见 [07 §4](07-试点交接与运营手册.md)；开发期迭代见 [06](06-迭代记录与版本说明.md) |

# AI 开源课程项目作业 · 出院随访与患者协作 业务挖掘

> FDE（Forward Deployed Engineer）九阶段实训 · 医疗场景业务挖掘 / 调研 / 需求定义 / MVP 闭环

[![CI](https://github.com/fangdisi070903-boop/ai-homework/actions/workflows/ci.yml/badge.svg)](https://github.com/fangdisi070903-boop/ai-homework/actions/workflows/ci.yml)

| 项目 | 内容 |
| --- | --- |
| 姓名 | 方帝斯 |
| 学号 | f25011202 |
| 班级 | f250117 |
| 课程 | AI 开源课程 · FDE 九阶段实训 |
| 训练项目 | 出院随访与患者协作（医疗 · 清禾综合医院） |
| 作业目录 | [`课程项目作业-出院随访与患者协作 业务挖掘/`](课程项目作业-出院随访与患者协作%20业务挖掘) |

> **声明**：本项目为课程模拟训练，医院、人物、科室、指标均为虚构；患者一律以 `MRN` 编号标识，不含任何真实患者信息。所有"通过/达标"结论均标注验证类型，未执行过的阶段如实写"未开展"。

---

## 一、快速导航

| 我想看… | 去哪里 |
| --- | --- |
| 老师要求 → 文件证据对照（3 分钟看懂评分点） | [00-作业总览与评分对照.md](课程项目作业-出院随访与患者协作%20业务挖掘/00-作业总览与评分对照.md) |
| 作业总说明（含目录结构、接口表、运行方法、评估结果） | [作业 README](课程项目作业-出院随访与患者协作%20业务挖掘/README.md) |
| 业务挖掘（触发事件、现状基线、立项决策链） | [01-业务挖掘.md](课程项目作业-出院随访与患者协作%20业务挖掘/01-业务挖掘.md) |
| 六角色访谈记录与证据台账 | [02-调研记录.md](课程项目作业-出院随访与患者协作%20业务挖掘/02-调研记录.md) |
| 现场流程还原、四来源收敛、需求与验收 | [03-现场调研分析.md](课程项目作业-出院随访与患者协作%20业务挖掘/03-现场调研分析.md) |
| 方案设计、权限矩阵、ROI、测试评估 | [05-方案设计与测试评估.md](课程项目作业-出院随访与患者协作%20业务挖掘/05-方案设计与测试评估.md) |
| 商业论证、KPI 树、RACI | [01A-商业论证与价值模型.md](课程项目作业-出院随访与患者协作%20业务挖掘/01A-商业论证与价值模型.md) |
| 架构设计（C4 / ADR / NFR / 故障 / STRIDE） | [05A-架构设计说明书.md](课程项目作业-出院随访与患者协作%20业务挖掘/05A-架构设计说明书.md) |
| 版本迭代、指标对比、缺陷闭环 | [06-迭代记录与版本说明.md](课程项目作业-出院随访与患者协作%20业务挖掘/06-迭代记录与版本说明.md) |
| 试点就绪、交接、Runbook、30/60/90 | [07-试点交接与运营手册.md](课程项目作业-出院随访与患者协作%20业务挖掘/07-试点交接与运营手册.md) |
| 部署、Docker、LLM 配置、演示命令 | [mvp/DEPLOY.md](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/DEPLOY.md) |
| 测试工具使用报告（工具 / 版本 / 命令 / 覆盖矩阵） | [08-测试工具使用报告.md](课程项目作业-出院随访与患者协作%20业务挖掘/08-测试工具使用报告.md) |
| 自测报告（八方面 24 条用例 + 缺陷清单） | [自测报告_f25011202_方帝斯.docx](测试报告_f25011202_方帝斯/自测报告_f25011202_方帝斯.docx) |
| Issue / PR 协作记录 | [协作记录/](协作记录/README.md) |
| 可运行 MVP 代码 | [mvp/](课程项目作业-出院随访与患者协作%20业务挖掘/mvp) |
| 开源许可 | [LICENSE](LICENSE)（MIT） |

---

## 二、交付物一览

| 要求 | 交付物 | 状态 |
| --- | --- | --- |
| 业务挖掘.md | [01-业务挖掘.md](课程项目作业-出院随访与患者协作%20业务挖掘/01-业务挖掘.md) | 完成 |
| 调研记录.md（含 JSON / CSV） | [02-调研记录.md](课程项目作业-出院随访与患者协作%20业务挖掘/02-调研记录.md)、[interviews.json](课程项目作业-出院随访与患者协作%20业务挖掘/data/interviews.json)、[interviews.csv](课程项目作业-出院随访与患者协作%20业务挖掘/data/interviews.csv) | 完成 |
| 现场调研分析.md | [03-现场调研分析.md](课程项目作业-出院随访与患者协作%20业务挖掘/03-现场调研分析.md) | 完成 |
| 项目原有资料 4 份 | [04-项目原有资料/](课程项目作业-出院随访与患者协作%20业务挖掘/04-项目原有资料) | 完成 |
| MVP · FastAPI | [mvp/app/main.py](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/app/main.py)（13 个接口） | 完成 |
| MVP · Harness | [mvp/harness/](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/harness)（35 条用例 + 执行器 + 报告） | 完成 |
| MVP · 知识库 RAG + 知识图谱 | [mvp/app/rag.py](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/app/rag.py)、[knowledge_base/](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/data/knowledge_base)、[kg_triples.csv](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/data/kg_triples.csv) | 完成（BM25 + 图谱；可选 LLM 生成） |
| MVP · 权限分层 | [mvp/app/auth.py](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/app/auth.py)（管理员 / 医生 / 随访护士 / 患者） | 完成 |
| MVP · 智能体（规则 + LLM 双引擎） | [mvp/app/agent.py](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/app/agent.py)（plan→act→observe→answer、8 工具、轨迹回放、LLM 失败自动降级） | 完成 |
| MVP · LLM 接入 | [mvp/app/llm.py](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/app/llm.py)、[prompts.py](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/app/prompts.py)（OpenAI 兼容、工具 schema、提示词、超时降级） | 完成（需配置密钥后真实调用） |

---

## 三、目录结构

```text
ai-homework/
├── README.md                         本文件（项目总览与入口）
└── 课程项目作业-出院随访与患者协作 业务挖掘/
    ├── README.md                     作业详细说明（接口表 / 运行方法 / 评估结果）
    ├── 00-作业总览与评分对照.md      要求 → 文件 → 证据索引（含课件 27 项任务落点）
    ├── 01-业务挖掘.md                STAGE 01
    ├── 01A-商业论证与价值模型.md     不作为成本 / KPI 树 / 收益公式 / RACI
    ├── 02-调研记录.md                STAGE 02-1（6 角色访谈 / 5 个矛盾点 / 18 条证据）
    ├── 03-现场调研分析.md            STAGE 02-2、02-3、03（流程 / 四来源收敛 / REQ-01～06）
    ├── 04-项目原有资料/              现场原始资料 4 份 + 资料清单
    ├── 05-方案设计与测试评估.md      STAGE 04/05/06（方案比较 / 权限矩阵 / ROI / 测试结论）
    ├── 05A-架构设计说明书.md         C4 / 时序 / ADR / NFR / 容量 / 故障 / STRIDE
    ├── 06-迭代记录与版本说明.md      版本 / 指标对比 / 缺陷闭环 / CHANGELOG / 回滚
    ├── 07-试点交接与运营手册.md      就绪清单 / 交接 / Runbook / 30-60-90 / 验收
    ├── data/                         访谈记录 JSON + CSV
    └── mvp/                          FastAPI 服务 + 知识库 + Harness + pytest
        ├── app/                      main / agent / llm / prompts / auth / rules / rag / store / audit
        ├── scripts/                  verify.sh / reset_data.py / llm_smoke.py
        ├── data/                     演示账号、随访任务、知识库、知识图谱
        ├── harness/                  cases.json、run_eval.py、report.json
        ├── tests/                    test_api.py + test_agent.py（16 条回归测试）
        ├── DEPLOY.md                 本地 / Docker / LLM 配置 / 演示命令
        ├── Dockerfile                容器构建（本机未验证构建）
        └── docker-compose.yml
```

---

## 四、快速开始

```bash
cd "课程项目作业-出院随访与患者协作 业务挖掘/mvp"

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python -m pytest -q            # 期望：16 passed
.venv/bin/python harness/run_eval.py     # 期望：35/35 通过，写入 harness/report.json
.venv/bin/uvicorn app.main:app --reload  # 交互式文档：http://127.0.0.1:8000/docs

# 可选：配置 LLM_* 环境变量后，跑一次真实模型闭环
.venv/bin/python scripts/llm_smoke.py

# 一键跑完全部检查（含建环境、装依赖、compileall）
bash scripts/verify.sh                   # 等价于 make verify
```

演示账号：`admin_qh / admin123`（管理员）、`doctor_wang / doc123`（医生）、`nurse_zhou / nurse123`（随访护士）、`patient_li / pat123`（患者）。

---

## 五、验证结果

| 项目 | 结果 | 说明 |
| --- | --- | --- |
| Harness 评估 | **35 / 35 通过（100%）** | 检索 12、边界与医疗红线 5、权限 6、分层规则 3、统计口径 1、幂等 1、异常校验 1、智能体 6；明细见 [report.json](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/harness/report.json) |
| pytest 回归 | **16 passed** | [test_api.py](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/tests/test_api.py) + [test_agent.py](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/tests/test_agent.py)（含本地 HTTP stub 验证真实 LLM 调用与降级） |
| 验证类型 | **模拟验证（接口层）** | 固定代码快照 + 固定评估集，可复现 |
| 未覆盖 | 真实 HIS 联调、真实临床模型调用、真实用户 UAT | 属阶段 07/08 内容，未伪造结果 |

---

## 六、九阶段进度

| 阶段 | 状态 | 产出 |
| --- | --- | --- |
| 01 业务挖掘 | 完成 | 01-业务挖掘.md |
| 02 现场调研 | 完成 | 02-调研记录.md、03 前半部分 |
| 03 需求定义 | 完成 | 03-现场调研分析.md |
| 04 方案设计 | 完成 | 05 §2–§4 |
| 05 构建集成 | 完成 | 05 §5–§7 + `mvp/app` |
| 06 测试评估 | 完成（模拟验证） | 05 §8–§10 + `mvp/harness/report.json`（35/35）+ 16 pytest |
| 07 客户试点 | 未开展 | 就绪清单、Runbook、验收表见 07 |
| 08 上线交接 | 未开展 | 三方签收与交接清单见 07 §2 |
| 09 运营迭代 | 未开展 | 30/60/90 指标见 07 §4；开发期迭代见 06 |

---

## 七、已知不足

- 知识库为 4 份院内资料的 BM25 检索实现；配置 LLM 后由模型组织答案，但仍强制带出处。
- 数据为虚构种子数据，未接真实 HIS，不能证明真实环境可用。
- LLM 为可选增强：已实现超时、失败降级与工具白名单；无密钥环境默认走规则引擎。
- 公网地址由课程平台托管：[followup-collab-mvp.app.workbuddy.host](https://followup-collab-mvp.app.workbuddy.host/?sharecode=EYVZSKCAPO)（2026-12-17 实测首页 200；该环境只开放首页，接口演示请本地运行），部署命令见 [DEPLOY.md](课程项目作业-出院随访与患者协作%20业务挖掘/mvp/DEPLOY.md)。
- ROI 为估算，收益归因未经验证，不作为投资承诺。

完整清单见 [00-作业总览与评分对照.md §6](课程项目作业-出院随访与患者协作%20业务挖掘/00-作业总览与评分对照.md)。

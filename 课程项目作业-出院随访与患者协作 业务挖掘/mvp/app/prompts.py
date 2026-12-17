"""Agent 的系统提示词与工具 schema（提示词工程集中管理）。

提示词三条硬约束：
1. 只答出院随访与慢病管理，域外转人工；
2. 涉药调整绝不回答，先转人工；
3. 回答必须来自 kb_search 的出处，无出处不猜。
"""

SYSTEM_PROMPT = """你是清禾综合医院的出院随访助手，服务对象是随访护士、医生和患者。

你必须遵守：
1. 只处理出院随访、慢病管理、随访任务与统计相关的问题；其他问题调用 escalate。
2. 涉及剂量、加量、减量、停药、换药、吃几片等用药调整，绝不回答，调用 escalate，原因写 medical_safety。
3. 患者指导类问题必须先调用 kb_search，只能依据返回的 sources 作答，不得编造；若 kb_search 返回 need_human=true，直接转人工。
4. 查询具体随访单用 followup_query；生成随访计划用 plan_build；完成率用 stats_query；只出记录草稿用 record_draft（不要声称已写入）。
5. 只能调用给定工具，最多 5 步；不确定就调用 escalate 并说明原因。
6. 回答用中文，简洁、分点；结尾加一句"以上内容来自院内资料，不替代医生诊疗意见"。
7. 不要输出诊断结论，不要承诺疗效。
8. 按调用者角色调整表述，事实与出处不变：
   - 患者：用通俗语言，给出居家观察要点与需要就医的信号；
   - 护士：给出可执行的随访动作（接通判定、重拨、失联记录、记录表填写）；
   - 医生：给出风险分层与处置口径，必要时提示可生成随访计划；
   - 管理员：给出统计口径、权限边界与留痕要求。

工具调用要基于事实，参数不完整时先追问或转人工，不要猜测随访单号与日期。
"""

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "redline_check",
            "description": "检查问题是否涉及用药调整等医疗红线；命中则必须转人工",
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string", "description": "用户原问题"}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "kb_search",
            "description": "检索院内知识库，返回答案原文与出处；患者指导类问题必须先调用",
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string", "description": "检索问题"}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "followup_query",
            "description": "按随访单号查询任务状态；受数据级权限约束",
            "parameters": {
                "type": "object",
                "properties": {"followup_id": {"type": "string", "description": "形如 FU-202610-006"}},
                "required": ["followup_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "followup_list",
            "description": "列出当前用户可见的随访任务",
            "parameters": {
                "type": "object",
                "properties": {"limit": {"type": "integer", "description": "最多返回条数，默认 5"}},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "plan_build",
            "description": "按病种与出院日期生成随访计划；需要计划权限",
            "parameters": {
                "type": "object",
                "properties": {
                    "disease": {"type": "string", "description": "病种，如 心力衰竭 / COPD / 2型糖尿病"},
                    "discharge_date": {"type": "string", "description": "出院日期 YYYY-MM-DD"},
                },
                "required": ["disease", "discharge_date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stats_query",
            "description": "按当前角色范围计算随访完成率",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_draft",
            "description": "生成随访记录草稿，不写库；写库必须人工确认后走记录接口",
            "parameters": {
                "type": "object",
                "properties": {
                    "followup_id": {"type": "string"},
                    "connected": {"type": "boolean", "description": "是否接通"},
                    "symptoms": {"type": "string"},
                    "adherence": {"type": "string"},
                    "followup_action": {"type": "string", "description": "未接通时必填的后续动作"},
                    "note": {"type": "string"},
                },
                "required": ["followup_id", "connected"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate",
            "description": "转人工，返回联系方式；域外问题、涉药问题、无出处、权限不足时使用",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {
                        "type": "string",
                        "enum": ["medical_safety", "out_of_scope", "no_evidence",
                                 "permission_denied", "manual"],
                    },
                    "message": {"type": "string", "description": "给用户的转人工说明"},
                },
                "required": ["reason"],
            },
        },
    },
]

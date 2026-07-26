# 领域先验知识模板

"""为特定主题注入领域先验知识，减少AI胡编乱造。

每个领域模板包含：
- 核心知识框架（必须覆盖的模块）
- 常见缺失点（AI容易忽略的）
- 推荐实践节点类型
"""


# ============================================================
# Agent 开发领域模板
# ============================================================

AGENT_DEVELOPMENT_KB = {
    "domain": "Agent 开发",
    "core_modules": [
        {
            "stage": "base",
            "code": "B1",
            "title": "Python 基础与 API 调用",
            "must_cover": [
                "Python 3.10+ 环境",
                "OpenAI SDK / httpx 调用 LLM API",
                "JSON 数据处理",
                "异步编程基础 (async/await)",
            ],
        },
        {
            "stage": "base",
            "code": "B2",
            "title": "LLM 原理与 Prompt Engineering",
            "must_cover": [
                "Transformer 基础概念",
                "Token 与上下文窗口",
                "System/User/Assistant 角色体系",
                "Prompt 设计模式（Few-shot/CoT/ReAct）",
                "温度参数与采样策略",
            ],
        },
        {
            "stage": "base",
            "code": "B3",
            "title": "LangChain/LlamaIndex 框架入门",
            "must_cover": [
                "LangChain 核心组件（Chain/Agent/Tool/Memory）",
                "LlamaIndex 检索架构",
                "Prompt Template 管理",
                "Output Parser",
            ],
        },
        {
            "stage": "strengthen",
            "code": "S1",
            "title": "Agent 架构模式",
            "must_cover": [
                "ReAct 模式（Reasoning + Acting）",
                "Plan-and-Execute",
                "Reflection/自反思",
                "Multi-Agent 协作架构",
                "工具选择与 Function Calling",
            ],
        },
        {
            "stage": "strengthen",
            "code": "S2",
            "title": "工具使用与 Function Calling",
            "must_cover": [
                "OpenAI Function Calling 协议",
                "自定义工具定义与注册",
                "工具输出格式化",
                "工具错误处理",
            ],
        },
        {
            "stage": "strengthen",
            "code": "S3",
            "title": "记忆系统与长期记忆",
            "must_cover": [
                "短期记忆（对话历史）",
                "长期记忆（向量数据库/SQLite）",
                "记忆检索策略",
                "记忆压缩与摘要",
            ],
        },
        {
            "stage": "strengthen",
            "code": "S4",
            "title": "RAG 与知识库集成",
            "must_cover": [
                "文档分块策略",
                "向量嵌入与相似度搜索",
                "检索增强生成架构",
                "知识库更新机制",
            ],
        },
        {
            "stage": "sprint",
            "code": "P1",
            "title": "实战：搭建一个完整 Agent",
            "must_cover": [
                "从0到1搭建一个可运行的Agent",
                "集成工具调用",
                "添加记忆功能",
                "错误处理与边界情况",
            ],
        },
        {
            "stage": "sprint",
            "code": "P2",
            "title": "Agent 评估与调试",
            "must_cover": [
                "评估指标设计",
                "Trace/日志系统",
                "Prompt 迭代优化",
                "A/B 测试方法",
            ],
        },
        {
            "stage": "sprint",
            "code": "P3",
            "title": "部署与生产化",
            "must_cover": [
                "API 服务化部署",
                "成本控制与速率限制",
                "安全护栏（输入过滤/输出验证）",
                "监控与告警",
            ],
        },
    ],
    "common_missing": [
        "初学者常忽略：异步编程在Agent中的重要性",
        "常缺：工具错误处理和回退机制",
        "常缺：成本意识（token消耗控制）",
        "常缺：安全考虑（prompt injection防护）",
    ],
    "practice_types": [
        "调用API实现简单聊天机器人",
        "用LangChain搭建带工具的Agent",
        "实现一个带记忆的对话Agent",
        "构建RAG知识库问答系统",
        "多Agent协作完成复杂任务",
    ],
}


def get_domain_kb(topic: str) -> dict | None:
    """根据选题匹配领域先验知识模板。

    简单的关键词匹配，未来可扩展为更智能的匹配。
    """
    topic_lower = topic.lower()
    agent_keywords = [
        "agent", "智能体", "langchain", "llamaindex",
        "react", "function calling", "tool use",
        "多agent", "multi-agent", "chatbot", "对话",
        "大模型应用", "llm application",
    ]
    for kw in agent_keywords:
        if kw in topic_lower:
            return AGENT_DEVELOPMENT_KB
    return None

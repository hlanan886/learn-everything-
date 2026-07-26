# Agent 开发黄金路线（参考基准）

"""为'Agent开发'主题设计的黄金标准学习路线，用于验证AI生成路线的质量。

这是人工设计的参考路线，包含10个核心节点、3个阶段、合理的依赖关系。
任何AI生成的路线都应该覆盖这些核心模块。
"""

GOLDEN_ROADMAP = {
    "summary": (
        "Agent开发学习路线从基础到实战，涵盖Python编程基础、LLM原理、"
        "LangChain框架、Agent架构模式、工具调用、记忆系统、RAG集成，"
        "最终通过完整项目实践掌握Agent开发全流程。"
    ),
    "stages": [
        {
            "name": "基础打底",
            "stage": "base",
            "goal": (
                "建立Agent开发所需的基础知识：Python编程能力、"
                "LLM API调用、Prompt Engineering和LangChain框架入门。"
                "这个阶段的目标是让你能写出调用LLM的Python代码。"
            ),
        },
        {
            "name": "强化训练",
            "stage": "strengthen",
            "goal": (
                "深入理解Agent的核心架构模式（ReAct/Plan-and-Execute）、"
                "工具调用机制、记忆系统设计以及RAG知识库集成。"
                "这个阶段后你应该能理解主流Agent框架的设计思路。"
            ),
        },
        {
            "name": "冲刺实战",
            "stage": "sprint",
            "goal": (
                "通过完整的实战项目串联所学知识，"
                "学会评估调试Agent、部署上线，"
                "并建立持续学习和跟进领域进展的方法论。"
            ),
        },
    ],
    "nodes": [
        {
            "code": "B1",
            "title": "Python 基础与异步编程",
            "description": (
                "Agent开发首先需要扎实的Python基础。本节涵盖Python 3.10+环境配置、"
                "asyncio异步编程（Agent中大量使用异步API调用）、"
                "JSON数据处理（LLM交互的核心格式）、"
                "装饰器和上下文管理器。重点理解协程、事件循环等概念，"
                "因为LangChain等框架底层大量使用async/await。"
            ),
            "stage": "base",
            "est_hours": 4.0,
            "difficulty": 2,
            "prerequisites": [],
            "resources": ["官方教程", "LeetCode简单题"],
        },
        {
            "code": "B2",
            "title": "LLM API 调用与 Prompt Engineering",
            "description": (
                "学习如何调用OpenAI/DeepSeek等LLM的API，包括同步和异步两种方式。"
                "重点掌握Prompt Engineering的核心技巧：System prompt设计、"
                "Few-shot示例、Chain-of-Thought推理提示、温度参数调优。"
                "学会用不同模型做对比测试，理解token消耗与成本的关系。"
                "这是Agent开发中最基础也是最重要的技能。"
            ),
            "stage": "base",
            "est_hours": 4.0,
            "difficulty": 2,
            "prerequisites": ["B1"],
            "resources": ["OpenAI文档", "Prompt Engineering指南"],
        },
        {
            "code": "B3",
            "title": "LangChain 框架入门",
            "description": (
                "LangChain是目前最流行的Agent开发框架。本节学习其核心组件："
                "Models（模型封装）、Prompts（提示词模板管理）、"
                "Chains（链式调用）、Output Parsers（结构化输出解析）。"
                "通过实际代码练习，学会用LangChain搭建一个简单的对话系统。"
                "了解LlamaIndex作为替代方案的特点。"
            ),
            "stage": "base",
            "est_hours": 5.0,
            "difficulty": 3,
            "prerequisites": ["B2"],
            "resources": ["LangChain文档", "官方Quickstart教程"],
        },
        {
            "code": "B4",
            "title": "实践：搭建第一个聊天机器人",
            "description": (
                "综合运用B1-B3的知识，从零搭建一个可以对话的聊天机器人。"
                "要求：支持多轮对话、使用Prompt模板、实现简单的状态管理。"
                "这是第一个里程碑，完成后你对整个技术栈有直观感受。"
            ),
            "stage": "base",
            "est_hours": 6.0,
            "difficulty": 3,
            "prerequisites": ["B3"],
            "resources": ["实战项目", "GitHub参考实现"],
        },
        {
            "code": "S1",
            "title": "Agent 架构模式：ReAct 与 Plan-and-Execute",
            "description": (
                "深入理解Agent的核心架构。ReAct模式让Agent在推理(Reasoning)和行动(Acting)"
                "之间交替，逐步解决问题。Plan-and-Execute模式先规划整体方案再分步执行。"
                "学习这两种模式的代码实现，理解它们的适用场景和局限性。"
                "阅读原始论文理解设计思想。"
            ),
            "stage": "strengthen",
            "est_hours": 4.0,
            "difficulty": 4,
            "prerequisites": ["B4"],
            "practices": ["手动实现ReAct循环"],
            "resources": ["ReAct论文", "LangChain Agent文档"],
        },
        {
            "code": "S2",
            "title": "工具使用与 Function Calling",
            "description": (
                "Agent的强大之处在于能使用工具。本节学习OpenAI的Function Calling协议、"
                "如何定义工具schema、如何让LLM选择合适的工具、如何处理工具输出。"
                "实战：给Agent添加搜索、计算、数据库查询等工具能力。"
                "重点学习工具错误处理和回退机制。"
            ),
            "stage": "strengthen",
            "est_hours": 5.0,
            "difficulty": 4,
            "prerequisites": ["S1"],
            "resources": ["OpenAI Function Calling文档", "LangChain Tools"],
        },
        {
            "code": "S3",
            "title": "记忆系统与上下文管理",
            "description": (
                "Agent需要记住历史对话和关键信息。本节学习短期记忆（对话历史管理）、"
                "长期记忆（向量数据库存储与检索）、记忆压缩（摘要关键信息）。"
                "理解不同记忆策略对Agent性能的影响，"
                "学会用SQLite或ChromaDB实现持久化记忆。"
            ),
            "stage": "strengthen",
            "est_hours": 4.0,
            "difficulty": 4,
            "prerequisites": ["S1"],
            "resources": ["LangChain Memory模块", "向量数据库教程"],
        },
        {
            "code": "S4",
            "title": "RAG 与知识库集成",
            "description": (
                "让Agent访问私有知识。学习文档分块策略、"
                "向量嵌入与相似度搜索、检索增强生成架构。"
                "实战：构建一个基于文档的知识库问答Agent，"
                "支持PDF/Markdown/网页等多种文档类型。"
                "学习如何评估检索质量并优化。"
            ),
            "stage": "strengthen",
            "est_hours": 5.0,
            "difficulty": 4,
            "prerequisites": ["S2", "S3"],
            "resources": ["LangChain RAG教程", "ChromaDB文档"],
        },
        {
            "code": "P1",
            "title": "实战：搭建一个完整的多工具Agent",
            "description": (
                "综合S1-S4的所有知识，从零搭建一个功能完整的Agent。"
                "要求：支持多工具调用、有记忆功能、能访问知识库。"
                "这是一个完整的毕业项目，建议用时2-3天。"
                "完成后你的Agent应该能自主完成复杂的多步骤任务。"
            ),
            "stage": "sprint",
            "est_hours": 10.0,
            "difficulty": 5,
            "prerequisites": ["S2", "S3", "S4"],
            "resources": ["毕业设计级项目"],
        },
        {
            "code": "P2",
            "title": "Agent 评估、调试与部署",
            "description": (
                "学会评估Agent的表现：设计评估指标、构建测试集、"
                "使用Trace系统追踪Agent决策过程。"
                "学习Prompt迭代优化的方法、A/B测试策略。"
                "最后将Agent部署为可用的API服务，"
                "处理并发、成本控制、安全护栏等问题。"
            ),
            "stage": "sprint",
            "est_hours": 8.0,
            "difficulty": 5,
            "prerequisites": ["P1"],
            "resources": ["LangSmith文档", "部署教程"],
        },
    ],
}


def get_golden_roadmap(topic: str) -> dict | None:
    """如果topic匹配已知黄金路线，返回参考路线。"""
    topic_lower = topic.lower()
    agent_keywords = [
        "agent", "智能体", "langchain", "llamaindex",
        "react", "function calling", "tool use",
        "chatbot", "对话机器人", "大模型应用",
    ]
    for kw in agent_keywords:
        if kw in topic_lower:
            return GOLDEN_ROADMAP
    return None

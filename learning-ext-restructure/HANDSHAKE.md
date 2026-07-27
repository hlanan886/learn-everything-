# 📘 员工协作手册 (HANDSHAKE.md)

**版本：** v0.1  
**生效日期：** 2026-07-27  

---

## 一、文档说明

本文件为学习引擎重构项目的协作协议，所有任务参与者必须严格遵守。

## 二、目录结构约定

```
learning-ext-restructure/
├── HANDSHAKE.md                  ← 本协议（必读）
├── shared-types/                 ← 前后端类型定义共享区
├── backend/                      # FastAPI 后端
│   ├── app.py                    # FASTAPI 主入口
│   ├── config.py                 # Pydantic Settings
│   ├── database.py               # SQLAlchemy Session
│   ├── models/                   # ORM 模型
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── learning_project.py
│   │   └── knowledge_node.py
│   ├── schemas/                  # Pydantic Request/Response
│   └── services/                 # 业务逻辑层
│       ├── study_service.py
│       ├── quiz_service.py
│       ├── dashboard_service.py
│       ├── review_service.py
│       ├── errorbook_service.py
│       └── llm_service.py
│   └── api/                      # API 路由层
│       └── routers/
│           ├── projects.py
│           ├── nodes.py
│           ├── study.py
│           ├── quiz.py
│           ├── auth.py
│           └── memories.py
├── frontend/                     # Next.js 前端
│   └── src/
│       ├── app/
│       ├── components/
│       ├── lib/
│       ├── types/
│       └── hooks/
└── e2e-tests/                    # 测试用例
```

## 三、协作原则

1. **唯一所有权**：每个文件有唯一的"所有者任务"，其他任务只能读取不能写入
2. **数据流向**：后端 Schema → Shared Types → Frontend TypeScrip
3. **小步合并**：每个任务完成后立即 git commit + push
4. **冲突仲裁**：出现冲突时由总调度员决定正确版本

## 四、验收标准（Backend Tasks）

- ✅ mypy --no-error-summary backend/ （无类型错误）
- ✅ flake8 backend/ （无风格警告）
- ✅ 所有函数都有完整 docstring
- ✅ 没有硬编码字符串魔法值
- ✅ 没有 import Gradio 组件
- ✅ 单元测试覆盖主要功能路径

## 五、验收标准（Frontend Tasks）

- ✅ tsc --noEmit frontend/ （TypeScript 编译无错误）
- ✅ ESLint 通过 (npm run lint)
- ✅ React 组件有 use client 标注
- ✅ 使用 lib/api.ts 封装 API 调用
- ✅ JSX 元素有 key 属性
- ✅ 样式以 Tailwind class 为主

---

> ⚠️ **重要提醒**：在执行任何代码生成或文件修改操作之前，请首先阅读并确认理解本协议内容。违反本协议产生的文件变更将被视为不合格，需要重新编写。
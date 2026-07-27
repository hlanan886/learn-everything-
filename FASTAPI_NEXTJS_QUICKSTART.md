# 🚀 FastAPI + Next.js 快速启动指南

## 概述

本文件指导您如何在不使用 Gradio 的情况下，启动学习 Agent 的 FastAPI 后端 + Next.js 前端组合系统。所有核心业务逻辑（路线规划、FSRS复习等）已从 `learning_ext/` 适配到 FastAPI 服务层。

## 前置条件

- [Python 3.11+](https://www.python.org/)（建议通过官方安装器或 pyenv 安装）
- [Node.js 18+](https://nodejs.org/)（含 npm）
- Git（可选，用于克隆项目）
- 本项目已包含全部依赖（`requirements.txt` 和 `package.json`）

## 第 1 步：创建并激活 Python 环境（如果尚未创建）

```bash
# 进入项目根目录
cd learn-everything-main

# 创建虚拟环境（Windows）
python -m venv .venv
\.venv\Scripts\activate

# 或使用 Unix-like shell
python3 -m venv .venv
source .venv/bin/activate

# 安装 Python 依赖
pip install -r backend/requirements.txt
```

## 第 2 步：初始化数据库表

首次运行需要确保 SQLite 中的学习表已存在。有两种方式：

**方法 A（推荐）**：让第一次启动自动创建  
启动一次 Gradio 或 custom_app.py 即可触发 `bootstrap.py` 中的 `SQLModel.metadata.create_all()`。完成后可以删除相关代码或不继续运行 Gradio。

**方法 B**：手动执行 SQL  
参考 `docs/database-schema.sql` 中的建表语句，用 sqlite3 客户端直接导入。

## 第 3 步：填充测试数据（可选但推荐）

为了让 Review Page 看到真实数据，运行填充脚本：

```bash
python fill_data.py
```

输出示例：
```
============================================================
📊 开始填充测试数据...
✅ 已创建项目 #1: 'Transformer 原理入门'
   ➤ 节点 [1.1] 序列到序列模型 (ID: 1)
   ...
✅ 共生成 6 张复习卡片

🎉 数据填充完成！
   • 项目数量: 1 (ID: 1)
   • 知识点数量: 6
   • 卡片数量: 6
```

## 第 4 步：配置 Next.js 环境变量

进入 `frontend/` 目录，创建或编辑 `.env.local`：

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
PORT=3000
```

如果没有 `.env.local`，请创建它（忽略 `.env.example` 中的示例内容）。

## 第 5 步：启动 FastAPI 后端

新开一个终端窗口，在项目根目录运行：

```bash
uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

预期输出：
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [...] using StatFilesLoader
INFO:     Started server process [...]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

访问 **http://127.0.0.1:8000/docs** 查看 Swagger API 文档。你应该能看到 `/memories/due/{project_id}`、`/memories/card/{id}/review` 等端点。

## 第 6 步：启动 Next.js 前端

在另一个终端窗口中：

```bash
cd frontend
npm install       # 如果尚未安装依赖
npm start         # 或 next dev
```

预期输出类似 Vercine/Next.js 的典型开发服务器日志。等待编译完成（约 10-30 秒）。

访问 **http://localhost:3000/review** 打开复习页面。

## 第 7 步：验证端到端流程

在 Review 页面中：

1. 顶部应显示 "正在加载..." 然后变为项目选择器
2. 如果步骤 3 中创建了项目 #1，它应该出现在下拉列表中
3. 选择项目后，页面显示今日待复习卡片列表（如有到期卡片）
4. 点击评分按钮（Again/Hard/Good/Easy），卡片会更新并自动跳至下一张
5. 打开浏览器开发者工具 → Network 标签，确认请求到了 `http://127.0.0.1:8000/memories/due/1` 且状态为 200

## 常见问题排查

| 问题 | 可能原因 | 解决方案 |
|------|---------|---------|
| FastAPI 启动时报 `ModuleNotFoundError: No named module 'fsns_review'` | 拼写错误未修正 | 搜索所有 `.py` 文件中的 `fsns_review`，统一改为 `fsnsreview` |
| Next.js 页面空白/无数据 | 没有调用到 API 或跨域阻止 | 检查 `NEXT_PUBLIC_API_BASE_URL` 是否正确；确认 CORS 允许 `http://localhost:3000` |
| `GET /memories/due/1` 返回空数组 | 数据库中无卡片数据 | 运行 `fill_data.py` 或通过 Gradio 先创建一个项目 |
| `POST /review` 评分后不刷新 | 前端状态管理未更新 | 检查 review.tsx 中是否调用了 `reviewApi.reviewCard` 并重新获取卡片列表 |

## 后续工作清单

以下功能模块尚未完全实现，按需推进：

- [ ] `/projects` 完整 CRUD（创建新项目、更新项目信息、列出项目列表）
- [ ] `/workbench/state/{pid}` 工作台状态接口（StudyWorkbench 所需）
- [ ] `/nodes` 节点状态更新（PATCH `/nodes/:id/status`）
- [ ] Auth/权限校验中间件（当前所有接口无鉴权）
- [ ] Flashcard 创建/编辑界面（当前只有只读查看）
- [ ] Dashboard 统计图表集成

## 卸载 Gradio（可选）

当您确认 FastAPI + Next.js 稳定可用后，可以安全地删除或注释掉以下文件和目录：

- `custom_app.py`
- `launcher.py`
- `kotaemon/`（如果您不再需要 RAG 功能）
- `learning_ext/pages/*.py`（Gradio Tab 实现）
- `learning_ext/app.py`

保持备份副本以防需要回滚。

---

**祝您开发顺利！** 🎓
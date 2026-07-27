[TASK-01] Backend 骨架
**状态：** ✅ 已完成

**创建文件：**
- backend/app.py（FastAPI 主入口）
- backend/config.py（Pydantic Settings）
- backend/deps.py（数据库依赖注入）
- backend/.env.template（环境变量模板）
- backend/requirements.txt（Python 依赖）

**关键函数/组件：**
- `app.py`: FastAPI 应用实例、CORS 中间件、健康检查端点 `/health`
- `config.py`: Settings 类（基于 pydantic_settings SettingsV2）、所有配置字段
- `deps.py`: `get_db()` 会话依赖函数、Base declarative_base

**阻塞问题：** 无 - 可以继续执行 TASK-02（数据库模型）和后续任务

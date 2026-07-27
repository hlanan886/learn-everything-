# 单元测试运行指南 (Backend Tests)

本文件描述了如何运行和管理 `backend/tests/` 目录下的 pytest 单元测试。

## 📋 前置条件

### 安装依赖
```bash
cd backend
pip install -r requirements.txt
pip install pytest pytest-cov
```

### 环境配置
确保 `.env` 或环境变量已正确设置（参考 `.env.template`）。由于测试使用 mock，不需要真实的数据库或 LLM 服务。

## 🚀 运行测试

### 方法一：运行全部测试
```bash
pytest backend/tests/ -v
```

### 方法二：指定测试文件
```bash
pytest backend/tests/test_study_service.py -v
pytest backend/tests/test_quiz_service.py -v
pytest backend/tests/test_api_routes.py -v
```

### 方法三：生成覆盖率报告
```bash
pytest backend/tests/ -v --cov=backend --cov-report=html
```
完成后打开 `html/index.html` 查看可视化覆盖率报告。

### 方法四：只运行失败用例
```bash
pytest backend/tests/ --lf
```

## 🧪 测试结构说明

| 测试文件 | 测试目标 |
|---------|---------|
| `conftest.py` | Fixture 配置和公共 fixture |
| `test_study_service.py` | `_build_nodes_data`, `_on_node_select`, `_set_status`, `_save_note`, `load_workbench_state` 等 |
| `test_quiz_service.py` | `_generate_quiz`, `_submit_answer`, `_check_complete`, `_analyze_weakness` 等 |
| `test_api_routes.py` | `/health`, `/api/auth/me` 等 API 端点 |

## 🔍 Mock 策略

所有测试都使用 `unittest.mock` 隔离外部依赖：

- **数据库会话**：使用 `MagicMock(spec=Session)` 模拟 SQLAlchemy Session
- **LLM 调用**：通过 `@patch("learning_ext.llm.chat")` 禁止真实网络请求
- **外部 HTTP 请求**：使用 `@patch` 拦截所有第三方服务调用

## ⚠️ 注意事项

1. **不要修改生产代码**：测试文件只能读取生产代码，不能修改 `backend/src/` 或任何源文件。
2. **保持独立性**：每个测试用例应独立运行，不依赖其他测试的状态。
3. **避免真实 API 调用**：所有外部服务必须 Mock，测试必须在离线环境下可运行。

## 📊 覆盖率目标

期望单元测试覆盖率达到 **≥70%**（使用 `pytest-cov` 测量）。

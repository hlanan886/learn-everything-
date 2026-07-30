# 🧪 Expert Test Framework - LearnEverything 专家测试体系完整文档

---

## 📁 项目结构说明

```
learn-everything-main/
├── expert_test_prompt.md            # 🎯 专业提示词模板（AI审查用）
├── expert_test_runner.py            # 🔬 自动化测试框架（代码执行用）
├── docs/
│   └── expert_test_prompt.md        # （副本，供人工参考使用）
├── testing/                         # 新目录：存放专项测试脚本
│   ├── frontend_tests/              # Cypress/E2E 测试
│   └── backend_tests/               # API 单元测试
└── .env                             # LLM API 配置（用于真实测试）
```

---

## 一、两种工作流模式

### 模式 A: AI 专家审查（Prompt 驱动）✨

**适用场景**：架构设计评审、新功能规划、代码重构方案审查

**操作流程**：

1. **准备输入材料**
   ```bash
   # 收集前端页面组件
   cp frontend/app/workbench/page.tsd /tmp/workbench.txt
   cp frontend/app/path-generator/page.tsd /tmp/pathgen.txt
   
   # 收集后端服务代码
   cp backend/services/study_service.py /tmp/study_svc.txt
   cp backend/services/fsrs_service.py /tmp/fsrs_svc.txt
   
   # 合并生成审查包
   cat > review_package.json << 'EOF'
   {
     "frontend_files": ["workbench/page.tsx", "path-generator/page.tsx"],
     "backend_services": ["study_service.py", "fsrs_service.py", "quiz_service.py"],
     "requirements": [
       "查缺补漏改为温故知新：每个功能模块应有对应的知识卡片关联",
       "数据分析改为知识图谱：所有学习数据需构建实体关系图"
     ]
   }
   EOF
   ```

2. **向 Claude 发送 prompt**
   
   将 `expert_test_prompt.md` 中的内容作为 System Prompt + User Prompt 的组合，附上准备好的 review_package.json。

3. **获得 AI 审查报告**
   - AI 会按照门禁规则逐项检查
   - 输出带缺陷编号的详细报告
   - 提供温故知新/知识图谱转型建议

---

### 模式 B: 自动化测试脚本运行（Code 驱动）🤖

**适用场景**：CI/CD 流水线、每日构建验证、回归测试

**操作流程**：

```bash
# 1. 启动后端服务（前置条件）
cd backend && python start_backend.py

# 2. 在另一个终端启动前端（如需要端到端测试）
cd frontend && npm run dev

# 3. 运行自动化测试套件
python expert_test_runner.py --module workbench

# 4. 查看测试结果
cat test_results/2026-07-30_report.json
```

---

## 二、门禁规则详解（含自动检测逻辑）

### P0 级别 - 严重阻断 (Critical Blockers)

| 规则 | 检测方式 | 修复建议 |
|------|---------|---------|
| **接口 Schema 不匹配** | 对比 Pydantic model fields 与 actual response | 运行 `uvicorn.app:app` 后访问 `/docs` 检查返回类型 |
| **权限缺失** | GET/PUT/DELETE 无 Token 请求测试 | 添加 `@Depends(get_current_user)` 装饰器 |
| **裸 SQL 操作** | grep 查询 SQL 语句 | 改用 SQLAlchemy ORM query 对象 |

### P1 级别 - 高挂警告 (High Priority)

| 规则 | 检测方式 | 修复建议 |
|------|---------|---------|
| **事务未提交** | 检查 CRUD 函数是否有 `session.commit()` | 封装为 `with db_session() as session:` 上下文管理器 |
| **缺少错误处理** | try-except 覆盖检查 | 添加自定义 ExceptionHandler |
| **单点超时** | timeout 参数检查 | 设置合理 timeout 值（API ≥5s，LLM ≥30s） |

### P2 级别 - 警示 (Warnings)

| 规则 | 检测方式 | 修复建议 |
|------|---------|---------|
| **状态不同步** | React Query cache time vs DB update | 设置 `cacheTime: 30000`, `staleTime: 10000` |
| **加载超时** | 首屏 FCP 测量优化 | 启用 SSR + 预加载关键资源 |

---

## 三、验收标准实施指南

### 3.1 功能性验收测试代码示例

```python
# backend/tests/test_api_compliance.py
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_project_list_returns_valid_structure():
    """验收标准：所有 API 端点返回成功状态"""
    resp = client.get("/api/projects/")
    assert resp.status_code == 200, "API 返回非 200"
    
    data = resp.json()
    assert "data" in data, "缺少 data 字段"
    assert isinstance(data["data"], list), "data 不是数组"
    assert len(data["data"]) >= 0, "数据结构有效"

def test_create_project_requires_auth():
    """验收标准：写操作必须鉴权"""
    resp = client.post("/api/projects/", json={"name": "Test"})
    assert resp.status_code in (401, 403), "应拦截未授权写入"
```

### 3.2 边缘场景测试

```python
def test_empty_data_state():
    """验收标准：空数据时 UI 有兜底"""
    # 先删除所有项目
    client.delete("/api/projects/", params={"all": True})
    
    resp = client.get("/api/projects/")
    assert resp.status_code == 200
    assert resp.json()["data"] == []  # 空列表而非 null

def test_invalid_input_validation():
    """验收标准：前端+后端双重校验"""
    resp = client.post("/api/projects/", json={"name": "<script>alert('xss')</script>"})
    # 应该接受并转义，或直接拒绝（取决于业务策略）
    assert resp.status_code in (201, 400)
```

---

## 四、温故知新 ↔️ 知识图谱转换实践

这是本测试体系的核心特色——**将测试成果转化为可复用的知识资产**。

### 4.1 缺陷知识卡片化

```markdown
## DEFECT-20260730-001: 未授权访问测验接口

### 📚 知识点卡片
- **类别**: Security/Authorization
- **原理**: JWT 鉴权中间件缺失
- **影响**: 用户可绕过权限直接操作他人数据
- **解决方案**: 在 quiz_router 添加 @require_auth 装饰器
- **关联模块**: `/api/quiz/*`, `auth.py`, `services/quiz_service.py`

### 🔄 知识图谱连接
```mermaid
graph LR
    A[Authentication] --> B(JWT Token Validation)
    B --> C[Protected Routes]
    C --> D[Quiz API]
    D --> E[Access Control List]
    
    classDef defect fill:#ffcccc,stroke:#cc0000;
    class DEFECT-20260730-001 defect;
```
```

### 4.2 测试用例知识库

每次新增的测试用例都应存入知识库：

```json
{
  "test_case_id": "TC-20260730-001",
  "module": "Auth",
  "type": "Security",
  "description": "未授权接口访问防护测试",
  "keywords": ["auth", "permission", "security", "jwt"],
  "related_defects": ["DEFECT-20260730-001"],
  "learning_objective": "理解前后端分离架构中的权限校验实现",
  "review_frequency": "every 7 days"  // 基于 FSRS 间隔重复
}
```

### 4.3 回归测试驱动的知识沉淀

```
🏃 Run Tests → ✅ All Pass → Archive to Knowledge Base
          ↓ ❌ Failure
       Fix Bug → Update Test Case → Add to Weekly Review Queue
```

---

## 五、持续集成建议

### `.github/workflows/expert-test.yml`

```yaml
name: Expert Test Suite

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest httpx
        
      - name: Start backend service
        run: |
          uvicorn app:app --port 8000 &
          sleep 2  # Wait for startup
      
      - name: Run expert tests
        run: python expert_test_runner.py --report json
      
      - name: Upload test results
        uses: actions/upload-artifact@v3
        with:
          name: test-results
          path: test_results/
```

---

## 六、快速启动命令集

```bash
# 1. 初始化测试环境
cp backend/.env.template backend/.env
npm install --prefix frontend

# 2. 启动所有服务（后台）
cd backend && start_backend.py &
cd frontend && npm run dev &

# 3. 执行一次完整测试
python expert_test_runner.py

# 4. 仅测试特定模块
python expert_test_runner.py --module auth
python expert_test_runner.py --module fsrs

# 5. 查看生成的报告
cat test_results/*.json

# 6. 手动运行 AI 审查（将 prompt 发送给 Claude）
cat docs/expert_test_prompt.md > prompt_for_cluade.txt
```

---

## 七、版本更新日志

| 日期 | 版本 | 变更内容 | 作者 |
|------|------|---------|------|
| 2026-07-30 | v1.0 | 初版：专家提示词 + 自动化测试框架 | Your Name |
| TODO | v1.1 | 添加 Cypress E2E 测试集成 | TBD |
| TODO | v1.2 | 添加知识图谱可视化审查工具 | TBD |

---

> **💡 核心理念**：这个测试体系不只是"找 bug"，而是通过系统化的"**发现-记录-转化-复习**"循环，将每一次代码迭代转化为组织的知识资产积累。这正是从"查缺补漏"走向"温故知新"，从"数据分析"升级为"知识图谱"的根本实践路径。

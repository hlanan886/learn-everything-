# E2E 测试运行指南 (端到端测试)

本文件描述了如何安装 Playwright 并运行 `e2e-tests/` 目录下的端到端测试。

## 📋 前置条件

### 安装 Node.js
确保已安装 Node.js (v16+ 或 LTS 版本)。

### 安装 Playwright
```bash
cd e2e-tests
npm init -y
npm install --save-dev @playwright/test
npx playwright install
```

### 依赖包（package.json）
```json
{
  "name": "e2e-tests",
  "version": "1.0.0",
  "scripts": {
    "test": "playwright test",
    "test:headed": "playwright test --headed"
  },
  "devDependencies": {
    "@playwright/test": "^1.40.0"
  }
}
```

## 🚀 运行测试

### 方法一：运行全部测试（无头模式）
```bash
cd e2e-tests
npm test
```

### 方法二：运行特定测试文件
```bash
npx playwright test test-workbench.spec.ts
npx playwright test test-quiz.spec.ts
```

### 方法三：有头模式调试
```bash
npx playwright test --headed
```
这将打开浏览器窗口，方便观察测试执行过程。

### 方法四：生成报告
```bash
npx playwright test --reporter=line
npx playwright show-report
```
完成后在浏览器中查看交互式报告。

## 🧪 测试用例说明

| 测试文件 | 测试场景 |
|---------|---------|
| `test-workbench.spec.ts` | 工作台全流程：加载页面、选择项目与节点、查看内容、聊天交互 |
| `test-quiz.spec.ts` | 测验全流程：生成测验、答题、查看结果 |

## 🔍 自动化操作说明

测试使用 Playwright 进行浏览器自动化操作：

- `page.goto(url)` – 导航到页面
- `page.locator(selector).click()` – 点击元素
- `page.locator(selector).fill('text')` – 输入文本
- `page.locator(selector).text_content()` – 获取文本断言
- `await expect(element).toBeVisible()` – 等待并断言元素可见

## ⚠️ 注意事项

1. **前端服务器必须先启动**：E2E 测试需要前端应用正在运行。确保已在本地启动了前端服务（通常端口 8080 或 3000）。
2. **网络请求 mock**：所有对后端的 API 调用应在前端通过 mock 服务拦截，确保测试不依赖后端服务状态。
3. **可重复性**：每个测试应自包含，能在干净环境下独立运行。

/**
 * 端到端测试：工作台页面 (Workbench Page)
 *
 * 测试场景：工作台加载全流程、节点选择、聊天交互
 *
 * 运行方式：
 *   npx playwright test e2e-tests/test-workbench.spec.ts
 */

import { test, expect } from '@playwright/test';

// ==================== Workbench Page 测试套件 ====================

test.describe('Workbench Page', () => {

  test.skip = process.env.SKIP_E2E ? true : false; // 可通过环境变量跳过 E2E 测试

  /**
   * 测试场景：工作台页面加载后，选择项目与节点并显示内容
   */
  test('should load workbench state after selecting project and node', async ({ page }) => {
    // 1. 访问工作台页面
    await page.goto('/workbench');

    // 2. 等待工作台区标题加载
    await expect(page.locator('text=📚 学习工作台')).toBeVisible({ timeout: 10000 });

    // 3. 等待项目选择器加载
    const projectSelector = page.locator('select[id*="project"], select[aria-label*="项目"]');
    await projectSelector.waitFor({ timeout: 5000 });
    expect(projectSelector).toBeVisible();

    // 4. 选择第一个项目（模拟已有测试数据）
    // 注意：实际 UI 中选择逻辑可能不同，这里使用最通用的方法
    await projectSelector.selectOption({ value: '1' });

    // 5. 等待课程列表加载
    await page.locator('text=课程列表').waitFor({ timeout: 5000 });

    const courseSelector = page.locator('select[id*="course"], select[aria-label*="课程"]');
    await courseSelector.waitFor({ timeout: 5000 });
    await courseSelector.selectOption({ value: '1' });

    // 6. 验证中栏显示了节点标题（等待 header 区域更新）
    await expect(page.locator('#le-node-header')).toHaveText(/.*Test Node.*|.*测试节点.*|.*Node Title/);

    // 7. 验证右侧内容区域有教学内容
    await expect(page.locator('#le-content-main')).toContainText(['学习', '课程内容', 'description']);

    // 8. 验证聊天组件存在且可见
    await expect(page.locator('.le-chatbot, #chat-container, [data-testid="chatbot"]')).toBeVisible();

    // 9. 验证进度条可见
    await expect(page.locator('.progress-bar, [id*="progress"]')).toBeVisible();
  });

  /**
   * 测试场景：发送聊天消息并获得流式响应
   */
  test('should submit a chat message and receive streaming response', async ({ page }) => {
    // 前置条件：确保工作台已加载（简化版，实际可复用上面的 test）
    await page.goto('/workbench');

    // 等待聊天输入框可用
    const chatInput = page.locator('#le-chat-input, [data-testid="chat-input"], textarea[placeholder*="输入问题..."]');
    await chatInput.waitFor({ timeout: 5000 });
    await expect(chatInput).toBeVisible();

    // 在聊天输入框中输入问题
    await chatInput.fill('什么是神经网络？');

    // 点击发送按钮
    const sendBtn = page.locator('button[text*="发送"], button[data-testid="send"], button[type="submit"]');
    await sendBtn.waitFor({ timeout: 3000 });
    await sendBtn.click();

    // 等待助手消息出现（流式响应会逐渐增加）
    await expect(page.locator('.chat-message.assistant, .message-ai, [role="status"]')).toContainText(
      ['神经网络', 'neural network', '网络', '人工智能'],
      { timeout: 15000 }
    );

    // 验证消息列表中至少有两条消息（用户 + 助手）
    await expect(page.locator('.chat-message.user, .message-user')).toHaveCount(1);
    await expect(page.locator('.chat-message.assistant, .message-ai')).toHaveCount(1);
  });

  /**
   * 测试场景：切换节点并验证内容更新
   */
  test('should navigate to next node and update content', async ({ page }) => {
    await page.goto('/workbench');

    // 等待课程列表 dropdown
    const courseDropdown = page.locator('select[id*="course"], select[aria-label*="课程"]');
    await courseDropdown.waitFor({ timeout: 5000 });

    // 选择一个节点
    await courseDropdown.selectOption({ value: '1' });

    // 等待下一次导航按钮出现
    await page.locator('button[text*="下一节"], button[data-testid="next-node"]').waitFor({ timeout: 5000 });

    // 点击下一节
    await page.locator('button[text*="下一节"], button[data-testid="next-node"]').click();

    // 验证内容更新（等待新节点标题）
    await expect(page.locator('#le-node-header')).not.toHaveText(/Test Node/);
    await expect(page.locator('#le-content-main')).toHaveText(/.*第二节.*|Second.*|Next/);
  });

  /**
   * 测试场景：设置节点状态并验证进度更新
   */
  test('should mark node as mastered and update progress', async ({ page }) => {
    await page.goto('/workbench');

    // 等待状态操作按钮
    await page.locator('button[text*="已掌握"], button[data-testid="status-mastered"]').waitFor({ timeout: 5000 });

    // 点击标记为已掌握
    await page.locator('button[text*="已掌握"], button[data-testid="status-mastered"]').click();

    // 验证成功提示
    await expect(page.locator('.toast, .notification, [role="alert"]')).toHaveText(/掌握了|成功|Mastered/);

    // 验证进度更新
    await expect(page.locator('#le-project-progress')).toHaveText(/100%|1\/1|已完成/);
  });

});

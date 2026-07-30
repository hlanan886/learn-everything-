import { test, expect } from '@playwright/test';

test.describe('Path Generator Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/path-generator');
  });

  test('基础渲染：页面元素完整性', async ({ page }) => {
    // 验证 React 已挂载渲染出主要内容
    const main = page.locator('main');
    await expect(main).toBeVisible({ timeout: 10000 });
    // 验证标题
    await expect(page.getByText('学习路线')).toBeVisible();
    // 验证输入框存在
    await expect(page.getByPlaceholder(/输入学习主题/)).toBeVisible();
    // 验证添加按钮
    await expect(page.getByRole('button', { name: '+ 添加' })).toBeVisible();
  });

  test('空状态：无项目时的提示文案', async ({ page }) => {
    // 清除 localStorage 中可能存在的 mock 数据
    await page.evaluate(() => localStorage.removeItem('mock_projects'));
    await page.reload();
    // 页面应显示提示文案
    await expect(page.getByText('输入学习主题开始规划路线')).toBeVisible();
  });

  test('错误状态：后端不可用时的降级体验', async ({ page }) => {
    // 拦截并阻塞 /api/projects 请求以模拟后端不可用
    await page.route('**/api/projects/*', route => route.abort());
    await page.reload();
    // 即使后端不可用，页面也应正常渲染
    const input = page.getByPlaceholder(/输入学习主题/);
    await expect(input).toBeVisible({ timeout: 10000 });
    // 用户仍可输入主题
    await input.fill('Python 机器学习');
    // 验证输入的内容
    await expect(input).toHaveValue('Python 机器学习');
    // 添加按钮应可用
    const addButton = page.getByRole('button', { name: '+ 添加' });
    await expect(addButton).toBeVisible();
  });
});

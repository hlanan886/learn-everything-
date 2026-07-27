/**
 * 端到端测试：测验页面 (Quiz Page)
 *
 * 测试场景：测验生成、答题流程、结果查看
 *
 * 运行方式：
 *   npx playwright test e2e-tests/test-quiz.spec.ts
 */

import { test, expect } from '@playwright/test';

// ==================== Quiz Page 测试套件 ====================

test.describe('Quiz Page', () => {

  test.skip = process.env.SKIP_E2E ? true : false; // 可通过环境变量跳过 E2E 测试

  /**
   * 测试场景：生成测验并回答第一题
   */
  test('should generate a quiz and submit an answer', async ({ page }) => {
    // 1. 访问测验页面
    await page.goto('/quiz');

    // 2. 等待测验页面标题加载
    await expect(page.locator('text=🎯 查漏补缺测验')).toBeVisible({ timeout: 10000 });

    // 3. 选择项目（下拉框）
    const projectSelect = page.locator('select#project, select[aria-label*="选择项目"], select[data-testid="project-select"]');
    await projectSelect.waitFor({ timeout: 5000 });
    await projectSelect.selectOption({ value: '1' });

    // 4. 点击「生成测验」按钮
    const generateBtn = page.locator('button:text("🎯 生成测验"), button[data-testid="generate-quiz"], button:has-text("生成测验")');
    await generateBtn.waitFor({ timeout: 5000 });
    await generateBtn.click();

    // 5. 等待测验题目加载完成（最多等待 30 秒，因为可能涉及 AI 生成）
    await expect(page.locator('text=共 5 题，开始第 1 题, text=第 1 题/共 5 题, [data-testid="question-number"]')).toBeVisible({ timeout: 30000 });

    // 6. 获取题目文本并验证题目存在
    const questionText = await page.locator('[data-testid="question-stem"]').textContent();
    expect(questionText).toBeTruthy();
    expect(questionText).toContain('问题'); // 通用占位符或实际题目

    // 7. 获取选项列表
    const optionButtons = page.locator('[data-testid="option-btn"]');
    const optionCount = await optionButtons.count();
    expect(optionCount).toBeGreaterThan(0);

    // 8. 选择第一个选项（A / 第一个可用答案）
    await optionButtons.first().click();

    // 9. 点击「提交答案」按钮
    const submitBtn = page.locator('button[text*="提交"], button[data-testid="submit-answer"], button[type="submit"]');
    await submitBtn.waitFor({ timeout: 5000 });
    await submitBtn.click();

    // 10. 等待批改结果显示（流式渲染可能需要时间）
    await expect(page.locator('text=✅ 正确, text=❌ 错误, [data-testid="feedback"], [data-testid="result"]')).toBeVisible({ timeout: 10000 });

    // 11. 验证反馈包含正确/错误信息
    const feedback = await page.locator('[data-testid="feedback"]').textContent();
    expect(feedback).toBeTruthy();

    // 12. 验证可以继续下一题（如果有）
    const nextBtn = page.locator('button[text*="下一题"], button[data-testid="next-question"]');
    if (await nextBtn.isEnabled()) {
      await nextBtn.click();
      await expect(page.locator('[data-testid="question-number"]')).toHaveText(/第 2 题|2\/5/);
    }
  });

  /**
   * 测试场景：完成整个测验并查看总结报告
   */
  test('should complete quiz and view summary report', async ({ page }) => {
    await page.goto('/quiz');

    // 快速设置项目并生成（复用之前的路径）
    const projectSelect = page.locator('select#project, select[aria-label*="选择项目"]');
    await projectSelect.selectOption({ value: '1' });

    const generateBtn = page.locator('button:text("🎯 生成测验"), button[data-testid="generate-quiz"]');
    await generateBtn.click();

    // 等待题目出现
    await expect(page.locator('[data-testid="question-number"]')).toBeVisible();

    // 自动答完所有题目（简化版：每道题选第一个选项）
    for (let i = 1; i <= 5; i++) {
      // 选择第一个选项
      await page.locator('[data-testid="option-btn"]').first().click();

      // 提交答案
      await page.locator('button[text*="提交"], button[data-testid="submit-answer"]').click();

      // 等待结果反馈
      await expect(page.locator('[data-testid="feedback"]')).toBeVisible();

      // 如果不是最后一题，进入下一题
      if (i < 5) {
        const nextBtn = page.locator('button[text*="下一题"], button[data-testid="next-question"]');
        if (await nextBtn.isEnabled()) {
          await nextBtn.click();
        } else {
          // 如果没有下一题按钮，可能是测验已完成
          break;
        }
      }
    }

    // 13. 等待测验完成提示
    await expect(page.locator('text=测验完成!, text=🎉 测验完成!'))
      .toBeTruthy() || expect(page.locator('text=共 5 题, text=得分')).toBeVisible();

    // 14. 验证总结报告包含分数
    await expect(page.locator('[data-testid="summary-report"]')).toContainText([
      '得分', '正确率', '正确', '全部完成', 'score', 'correct'
    ]);

    // 15. 验证错题回顾区域存在（如果有错题）
    const wrongReview = page.locator('[data-testid="wrong-review"]');
    if (await wrongReview.isVisible()) {
      await expect(wrongReview).toContainText('错题');
    }
  });

  /**
   * 测试场景：弱项分析功能查看诊断报告
   */
  test('should view weakness analysis report', async ({ page }) => {
    await page.goto('/quiz');

    // 先生成一些测验（简化：直接访问分析页面）
    const analyzeBtn = page.locator('button[text*="弱项分析"], button[data-testid="weakness-analysis"], button:has-text("分析弱点")');
    if (analyzeBtn.isEnabled()) {
      await analyzeBtn.click();
    }

    // 等待分析报告加载
    await expect(page.locator('text=薄弱点分析, text=📊 错题分布, [data-testid="weakness-report"]')).toBeVisible({ timeout: 10000 });

    // 16. 验证包含错误类型统计
    const errorTypes = page.locator('.error-type-badge, [class*="error"]');
    if ((await errorTypes.count()) > 0) {
      await expect(errorTypes).toContainText(['概念盲区', '计算失误', '审题错误', '回答不完整']);
    }

    // 17. 验证建议内容存在
    await expect(page.locator([text='建议', text='Suggestion', text='建议：'])).toBeVisible();
  });

});

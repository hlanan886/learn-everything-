# 🤖 Python 自动化运行器 - VSCode 配置

**自动检测无响应、防止程序卡死挂起**

---

## 📁 文件说明

| 文件 | 用途 |
|------|------|
| `automated_runner.py` | 核心自动化运行器，带超时监控和优雅退出 |
| `.vscode/tasks.json` | VSCode 任务配置（一键运行测试） |
| `.vscode/launch.json` | VSCode 调试配置（带断点调试） |

---

## ⚙️ 快速使用

### 1. 修改最大运行时间
编辑 `automated_runner.py` 顶部的配置：
```python
MAX_TEST_TIME = 600      # 默认 10分钟 (秒)
TIMEOUT_CHECK_INTERVAL = 90  # 每 90秒检查一次
MAX_RETRIES = 2          # 失败自动重试次数
```

### 2. 运行测试
- **快捷键**: `Ctrl+Shift+P` → 选择 "Tasks: Run Task" → 选择 "运行测试 (自动化)"
- 或直接点击 VSCode 侧边栏的 "测试" 图标 → 点击 "▶️ 运行测试"

### 3. 调试脚本
- 按 `F5` 启动调试
- 选择 "Python 自动化测试调试"
- 设置断点后按 `F5` 开始

### 4. 中断处理
- 如果程序无响应超过 10 分钟，会自动提示并清理
- 可按 `Ctrl+C` 手动中断，会优雅退出
- 不会留下僵尸进程或临时文件残留

---

## 🔧 自定义你的命令

在 `automated_runner.py` 的主函数部分替换示例：

```python
if __name__ == "__main__":
    # 选项A: 运行 pytest 测试
    result = run_pytest(target="tests/", extra_args=["-v"])
    
    # 选项B: 运行其他命令
    # result = run_automation(["pip", "install", "-r", "requirements.txt"])
    
    # 选项C: 运行部署脚本  
    # result = run_deployment_script("deploy.py")
```

---

## 🛡️ 保护特性

✅ **自动超时检测** - 程序卡住时自动提醒  
✅ **优雅中断处理** - Ctrl+C 安全退出  
✅ **自动重试机制** - 临时故障自动恢复  
✅ **心跳日志** - 长时间运行保持输出  
✅ **清理钩子** - 异常时释放资源  
✅ **VSCode 集成** - 任务/调试无缝衔接

---

## ❓ 常见问题

**Q: 为什么测试有时还是会卡住？**  
A: 这个方案会检测和报告超时，但如果底层代码有真正的死锁，仍可能需要更深入的调试。建议先测试单个模块定位问题。

**Q: 可以改时间吗？**  
A: 可以，修改 `MAX_TEST_TIME` 即可。例如设为 `1800` (30分钟)。

**Q: 如何让重启后自动恢复进度？**  
A: 这需要在你的业务逻辑中添加状态保存，本工具主要关注进程管理层面。

---

## 📚 文档参考

- [Python subprocess](https://docs.python.org/zh-cn/3/library/subprocess.html)  
- [Python signal](https://docs.python.org/zh-cn/3/library/signal.html)  
- [VSCode Tasks](https://code.visualstudio.com/docs/editor/tasks)  
- [VSCode Debugging](https://code.visualstudio.com/docs/python/debugging)

# 项目总览

> 每次新工作会话默认只读取本文件。首次维护时补充真实信息；路线变化后立即同步。
> 本目录不得记录密钥、令牌、完整个人信息或未脱敏工具输出。

## 基本信息

- 项目名称：学习 Agent (Learn Everything)
- 项目 ID：未填写
- 项目负责人：redmaplewww / Local
- 风险等级：未分级
- 当前阶段：开发中
- 当前状态：规划中
- 最后更新：2026-07-24

## 项目目标

- 构建一个 Windows 桌面应用，给任意选题后由 AI 制定学习路线 + 辅助搭建系统环境 + 给出实操
- 集成知识库、文献管理、学习进度跟踪、艾宾浩斯记忆曲线复习、查漏补缺测验
- 基于 Kotaemon (RAG 底座) + FSRS v6 (记忆算法) + 自建学习特化模块
- 打包成 exe，双击即用，便携分发

## 范围

### 包含

- launcher.py — 桌面启动器（Gradio 后端 + PyWebView 桌面窗口）
- custom_app.py — 后端入口
- kotaemon/ — RAG 底座（fork，不改动）
- learning_ext/ — 学习特化代码（路线/复习/测验/看板等）
- setup.bat / run.bat — 环境初始化和启动脚本
- build_exe.bat / pack_portable.bat — PyInstaller 打包脚本

### 非目标

- 修改 kotaemon 源码（保持上游兼容）
- 移动端支持
- 服务器端部署

## 技术路线与关键约束

- Python 桌面应用（PyWebView + Gradio）
- RAG 底座：Kotaemon（fork）
- 记忆算法：FSRS v6
- 打包：PyInstaller
- 推荐 LLM：DeepSeek（需配置 API key）
- 仅限 Windows 桌面

## 数据与安全边界

- 数据分类：用户学习资料、API keys（存储在 kotaemon/.env）
- 敏感信息处理：只记录脱敏摘要、证据 ID 和受控位置，不粘贴原始敏感数据
- API key 由用户自行配置，项目不包含任何密钥

## 当前焦点

- 下一里程碑：完善学习路线生成与复习系统
- 当前工作重点：项目治理结构初始化
- 主要阻塞：无已知阻塞

## 按需读取索引

| 当前任务 | 追加读取 |
|---|---|
| 规划、实施、阻塞处理 | `PROJECT_PROGRESS.md` |
| 新增、修改、删除功能 | `PROJECT_FEATURES.md`；实施时同时读进度 |
| 版本号、发布、升级、兼容性 | `PROJECT_VERSIONS.md` |
| 测试、交付、完成声明 | `PROJECT_ACCEPTANCE.md` |
| 跨领域路线变更或一致性审计 | 全部文件 |

## 路线变更记录

按时间倒序追加：决定 ID、日期、决定、原因、影响、证据 ID、确认来源和复审条件。

- 暂无记录。

# Desktop TODO - 任务计划

## 目标
Windows 桌面贴边小窗 To-Do 应用：DeepSeek 分解任务、可勾选、磨砂透明、四边停靠/隐藏。

## 阶段

| 阶段 | 内容 | 状态 |
|------|------|------|
| 1 | 项目骨架、依赖、配置持久化 | complete |
| 2 | 贴边停靠窗口（QQ 式悬停展开） | complete |
| 3 | 磨砂/透明背景（Windows Acrylic） | complete |
| 4 | DeepSeek API 任务分解 | complete |
| 5 | To-Do 列表 UI 与本地存储 | complete |
| 6 | 设置面板（API、外观、停靠边） | complete |

## 技术选型
- Python 3.10+ / PyQt6
- DeepSeek OpenAI 兼容 API
- Windows SetWindowCompositionAttribute 实现磨砂

## 错误记录
| 错误 | 尝试 | 解决 |
|------|------|------|

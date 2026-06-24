# 调研发现

## DeepSeek API
- Base URL: `https://api.deepseek.com`
- 兼容 OpenAI Chat Completions: `POST /v1/chat/completions`
- 模型: `deepseek-chat`

## Windows 磨砂效果
- 使用 `SetWindowCompositionAttribute` + `ACCENT_ENABLE_ACRYLICBLURBEHIND`
- PyQt6 无边框窗口 + WA_TranslucentBackground

## QQ 式贴边
- 窗口固定停靠屏幕四边之一
- 隐藏时只露出 6px 边缘条
- 鼠标进入边缘条 → 动画滑出；离开 → 滑回隐藏

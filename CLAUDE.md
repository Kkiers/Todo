# Desktop TODO

PyQt6 桌面待办应用，贴边停靠 + AI 任务分解 + 多主题（cosmos / dark / light）。

## 项目结构

```
app/
├── config.py              # 配置读写 (~/.desktop_todo/config.json)
├── services/
│   ├── deepseek_client.py # DeepSeek API：任务分解 + 智能分组
│   └── task_store.py      # 任务数据持久化（读写 config.json）
├── ui/
│   ├── theme.py           # 三套主题调色板 + 所有 QSS 生成函数
│   ├── main_window.py     # 主窗口 EdgeDockWindow（UI 骨架 + 全部业务逻辑）
│   ├── task_group.py      # TaskGroupHeader 分组标题组件
│   ├── task_title_label.py
│   ├── planet_widget.py
│   ├── star_ring.py
│   ├── galaxy_background.py
│   ├── galaxy_progress.py
│   ├── cosmos_background.py
│   ├── cosmic_messages.py
│   ├── glass_panel.py
│   ├── ink_fog_edge.py
│   ├── firework.py        # 完成庆祝特效
│   ├── motto_banner.py
│   ├── motto_letter.py
│   └── settings_dialog.py
└── utils/
    ├── hotkey.py           # 全局热键 Ctrl+Alt+T
    └── windows_blur.py     # Windows 亚克力模糊效果
```

## 三套主题

在 `app/ui/theme.py` 的 `THEMES` 字典中定义，键名为 `cosmos`、`dark`、`light`：

- **cosmos** — 星河深空主题（`glass=True`，深色背景 + 玻璃面板 + 星尘粒子）
- **dark** — 经典暗色（无玻璃、实色面板）
- **light** — 经典亮色

通过 `is_cosmos_theme(name)` / `is_cosmos(palette)` / `get_palette(name)` 获取和判断主题。

## 关键规则：跨主题 UI 颜色

**所有新增的 UI 控件必须在三套主题下都有对应的颜色，不能只测一套就提交。**

具体做法：
1. 控件颜色不要硬编码，必须从 `palette` 字典取值（如 `p['text_muted']`、`p['accent']`、`p['field_bg']` 等）
2. 新增控件样式优先使用已有的 palette token；如果没有合适的，需要在三套 `THEMES` 字典里都补充对应的键
3. 如果控件样式可能被父级 QSS 覆盖（如 QPushButton 被 `panel_qss` 的全局规则覆盖），应通过 `theme.py` 中的独立函数生成 QSS，然后在控件的 `update_theme()` 里直接 `setStyleSheet`，确保优先级
4. 修改完成后在 cosmos / dark / light 三套主题下各测试一遍

参考模式：`group_header_controls_qss()` 函数 — 为 TaskGroupHeader 中的折叠箭头、+ 按钮、内联输入框生成独立 QSS，通过直接 `setStyleSheet` 绑到控件上，避免被 `panel_qss` 的全局样式覆盖。

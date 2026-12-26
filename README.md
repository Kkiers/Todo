# Desktop TODO

Windows 桌面贴边 To-Do 小工具：用 DeepSeek 把一句话自动分解成可勾选任务。

## 功能

- 贴边停靠（上/下/左/右），鼠标移开自动隐藏，只留一条边缘
- 鼠标移到边缘自动滑出（类似 QQ 侧栏）
- Windows Acrylic 磨砂半透明背景，可在设置里换配色
- 输入描述 → DeepSeek 自动分解任务 → 勾选完成
- 不使用 AI 也能直接创建任务组和第一条任务
- 长任务会自动换行，双击可编辑
- API Key 与任务本地保存

## 安装

```bash
cd d:\PycharmProject\desktopTODO
pip install -r requirements.txt
```

## 运行

```bash
python main.py
```

首次运行请点击 ⚙ 设置，填入你的 [DeepSeek API Key](https://platform.deepseek.com/)。

## 配置位置

`%USERPROFILE%\.desktop_todo\config.json`

## 使用说明

1. 在底部输入框描述你要做的事，回车或点「分解」，AI 会生成 3–8 条子任务
2. 点「新建任务组」可以跳过 AI，直接填写任务组名称和第一条任务
3. 点任务组标题旁的「+」继续添加任务，双击任务内容可以编辑
4. 📌 可切换「自动隐藏到边缘」
5. 靠停靠边一侧可拖拽调整窗口宽/高

## 隐藏后如何唤起

窗口不会消失，只是缩到屏幕边缘。可用以下任一方式找回：

1. **鼠标移到屏幕边缘**：默认停靠在右边缘，找一条蓝色「TODO」细条，鼠标移上去会自动滑出
2. **全局快捷键**：按 `Ctrl + Alt + T` 显示/隐藏
3. **系统托盘**：任务栏右下角托盘区，点击蓝色 **T** 图标（双击或右键选「显示窗口」）
4. **固定显示**：点窗口内 📌 按钮，关闭自动隐藏后窗口会一直停在那里

## 技术栈

Python 3.10+ · PyQt6 · DeepSeek API

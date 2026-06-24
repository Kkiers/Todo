' 静默启动 Desktop TODO（无 CMD 黑窗）
' 建议运行 setup_launcher.ps1 创建桌面快捷方式；也可直接双击本文件。

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

appDir = fso.GetParentFolderName(WScript.ScriptFullName)
mainPy = appDir & "\main.py"

If Not fso.FileExists(mainPy) Then
    MsgBox "找不到 main.py，请确认 launch.vbs 位于项目根目录。", vbCritical, "Desktop TODO"
    WScript.Quit 1
End If

shell.CurrentDirectory = appDir
shell.Run "pythonw """ & mainPy & """", 0, False

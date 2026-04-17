' Gamma Squeeze Radar - Silent Launcher (no console window)
' Double-click this file to open the app directly.

Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Change to script folder
strPath = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strPath

' If not installed yet, prompt to run Setup
If Not fso.FileExists(strPath & "\.installed") Then
    MsgBox "Please run Setup.bat first to install dependencies.", 48, "Gamma Squeeze Radar"
    WScript.Quit
End If

' Launch via venv's pythonw.exe (silent, no console)
pyw = """" & strPath & "\.venv\Scripts\pythonw.exe"""
script = """" & strPath & "\desktop_app.py"""
WshShell.Run pyw & " " & script, 0, False

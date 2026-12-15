Option Explicit
Dim fso, root, shell, exe, command
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
root = fso.GetParentFolderName(WScript.ScriptFullName)
exe = shell.ExpandEnvironmentStrings("%SystemRoot%") & "\System32\WindowsPowerShell\v1.0\powershell.exe"
command = """" & exe & """ -NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & root & "\launcher.ps1"""
shell.Run command, 0, False

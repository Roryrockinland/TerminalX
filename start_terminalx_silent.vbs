Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
serverPy = baseDir & "\terminalx_bridge_server.py"
shell.Run "pythonw """ & serverPy & """ --open", 0, False

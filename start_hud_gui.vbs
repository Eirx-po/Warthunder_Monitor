' War Thunder HUD Launcher - console-free starter.
' Double-click this file: no cmd window, no taskbar button.
' The GUI writes its own traceback to wt_gui_error.log (pythonw has no console).
Option Explicit

Dim sh, fso, here, pyw, bootPy, scriptPath, logPath, q, cmdLine, rc
Dim depsScript, depsLog, depsCmd
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = here
q = Chr(34)

' ---- Step 1: ensure dependencies BEFORE importing PyQt5 -----------------
' wt_deps.py is stdlib-only, so it runs even when PyQt5 is missing. It
' creates .venv_wt if needed and installs PyQt5 into it. Hidden + waited.
' Pick any python that can run stdlib (venv first, managed python as fallback).
bootPy = here & "\.venv_wt\Scripts\pythonw.exe"
If Not fso.FileExists(bootPy) Then
    bootPy = "C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\pythonw.exe"
End If
depsScript = here & "\wt_deps.py"
depsLog = here & "\wt_deps.log"
depsCmd = q & bootPy & q & " -u " & q & depsScript & q & " --check"
rc = sh.Run(depsCmd, 0, True)
If rc <> 0 Then
    MsgBox "Dependency check failed - PyQt5 could not be prepared." & vbCrLf & vbCrLf _
           & "See wt_deps.log:" & vbCrLf & ReadTail(depsLog), vbCritical, "WT HUD Dependencies"
    WScript.Quit 1
End If

' ---- Step 2: launch GUI with the persistent venv python ------------------
' The dependency step may have just created .venv_wt, so resolve again here.
' Using the venv python (not managed python) avoids the periodic wipe that
' silently kills PyQt5.
pyw = here & "\.venv_wt\Scripts\pythonw.exe"
If Not fso.FileExists(pyw) Then
    pyw = "C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\pythonw.exe"
End If
scriptPath = here & "\wt_hud_launcher_gui.py"
logPath = here & "\wt_gui_error.log"

cmdLine = q & pyw & q & " -u " & q & scriptPath & q
rc = sh.Run(cmdLine, 0, True)

If rc <> 0 Then
    MsgBox "Launcher exited with an error (code " & rc & ")." & vbCrLf & vbCrLf _
           & ReadTail(logPath), vbCritical, "WT HUD Launcher"
End If

Function ReadTail(path)
    Dim f, txt
    ReadTail = "(no log file)"
    On Error Resume Next
    If Not fso.FileExists(path) Then Exit Function
    Set f = fso.OpenTextFile(path, 1, False)
    If Err.Number <> 0 Then Exit Function
    txt = f.ReadAll
    f.Close
    If Len(txt) > 2000 Then txt = Right(txt, 2000)
    ReadTail = txt
End Function

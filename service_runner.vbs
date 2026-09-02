Option Explicit
Dim oShell, oFSO, sLogFile, sCmd, sWorkDir, tStart, tDuration, nExitCode

Set oShell = CreateObject("WScript.Shell")
Set oFSO  = CreateObject("Scripting.FileSystemObject")

sWorkDir = "C:\Users\Windows CS\OneDrive\Desktop\soat_bot"
sLogFile = sWorkDir & "\bot_log.txt"
sCmd = """C:\Users\Windows CS\AppData\Local\Programs\Python\Python312\pythonw.exe"" """ & sWorkDir & "\bot.py"""

oShell.CurrentDirectory = sWorkDir

Do While True
    tStart = Timer()

    Dim oLog
    On Error Resume Next
    Set oLog = oFSO.OpenTextFile(sLogFile, 8, True)
    If Not oLog Is Nothing Then
        oLog.WriteLine Now & " [SERVICE] Bot ishga tushirilmoqda (100% YASHIRIN / WINDOWLESS)..."
        oLog.Close
    End If
    On Error Goto 0

    ' 0 = vbHide (Oynasiz / CMD popupsiz background execution), True = process tugaguncha kutadi
    nExitCode = oShell.Run(sCmd, 0, True)
    tDuration = Timer() - tStart

    On Error Resume Next
    Set oLog = oFSO.OpenTextFile(sLogFile, 8, True)
    If Not oLog Is Nothing Then
        oLog.WriteLine Now & " [SERVICE] Bot to'xtadi (ExitCode=" & nExitCode & ", Ishlash vaqti=" & Round(tDuration, 1) & "s)..."
        oLog.Close
    End If
    On Error Goto 0

    ' Agarda bot 5 soniyadan kam vaqtda to'xtasa, takroriy zanjirli qayta tushishni oldini olish uchun 10 soniya kutadi
    If tDuration < 5 Then
        WScript.Sleep 10000
    Else
        WScript.Sleep 2000
    End If
Loop


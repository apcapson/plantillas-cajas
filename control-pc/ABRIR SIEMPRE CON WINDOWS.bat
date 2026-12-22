@echo off
rem Pone (o quita) un acceso directo en la carpeta de Inicio de Windows
set "LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Mi PC en el iPhone.lnk"
if exist "%LNK%" (
  del "%LNK%"
  echo   Listo: ya NO se abrira solo al prender la PC.
  pause
  exit /b
)
set "DESTINO=%~dp0ABRIR.bat"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK);$s.TargetPath=$env:DESTINO;$s.Arguments='--callado';$s.WindowStyle=7;$s.Save()"
echo   Listo: se abrira solo, minimizado, cada vez que entres a Windows.
echo   Para quitarlo, abre este archivo otra vez.
pause

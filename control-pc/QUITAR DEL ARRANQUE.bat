@echo off
rem Quita el programa del arranque de Windows. Si ya estaba quitado, lo vuelve a permitir.
set "LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Mi PC en el iPhone.lnk"
set "MARCA=%LOCALAPPDATA%\MiPCenIPhone\sin-arranque.txt"
if exist "%MARCA%" goto :poner
if not exist "%LOCALAPPDATA%\MiPCenIPhone" mkdir "%LOCALAPPDATA%\MiPCenIPhone"
echo no> "%MARCA%"
if exist "%LNK%" del "%LNK%"
echo.
echo   Listo: ya NO arrancara con Windows.
echo   Si te arrepientes, abre este archivo otra vez.
goto :fin
:poner
del "%MARCA%"
echo.
echo   Listo: abre ABRIR.bat y volvera a arrancar con Windows.
:fin
echo.
if not "%CI%"=="true" pause

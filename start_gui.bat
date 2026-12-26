@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"

set "PY_WITH_QT="
set "PY_FALLBACK="
set "IN_LOCAL_VENV=0"

rem 1. 优先检查同目录虚拟环境
call :check_py "%~dp0.venv\Scripts\python.exe" 1
call :check_py "%~dp0venv\Scripts\python.exe" 1

rem 2. 检查 PATH 中的 python（自动跳过 Microsoft Store 空壳）
for /f "delims=" %%P in ('where python 2^>nul') do call :check_py "%%~P" 0

rem 3. 检查 Windows py 启动器
for /f "delims=" %%P in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do call :check_py "%%~P" 0

rem 4. 检查常见安装路径
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python*") do call :check_py "%%~D\python.exe" 0
for /d %%D in ("%ProgramFiles%\Python*") do call :check_py "%%~D\python.exe" 0
for /d %%D in ("C:\Python*") do call :check_py "%%~D\python.exe" 0
call :check_py "%USERPROFILE%\miniconda3\python.exe" 0
call :check_py "%USERPROFILE%\anaconda3\python.exe" 0

if defined PY_WITH_QT (
    set "PY_EXE=%PY_WITH_QT%"
    goto :launch_gui
)

if not defined PY_FALLBACK goto :no_python

set "PY_EXE=%PY_FALLBACK%"
echo [信息] 找到 Python: "%PY_EXE%"
echo [信息] 当前环境尚未安装 PySide6。

set "CONFIRM="
if "%IN_LOCAL_VENV%"=="1" (
    set /p "CONFIRM=是否在当前虚拟环境中安装 PySide6？[Y/N]: "
) else (
    set /p "CONFIRM=是否在本目录创建 .venv 虚拟环境并安装 PySide6？[Y/N]: "
)
if /i not "%CONFIRM%"=="Y" (
    echo [提示] 已取消安装。请手动准备包含 PySide6 的环境后运行：pip install -r requirements.txt
    pause
    exit /b 1
)

if "%IN_LOCAL_VENV%"=="0" (
    echo [信息] 正在创建本地虚拟环境 .venv ...
    "%PY_EXE%" -m venv "%~dp0.venv"
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败，请检查 Python venv 模块是否可用。
        pause
        exit /b 1
    )
    set "PY_EXE=%~dp0.venv\Scripts\python.exe"
)

echo [信息] 正在安装 PySide6 ...
"%PY_EXE%" -m pip install PySide6
if errorlevel 1 (
    echo [信息] 官方 PyPI 安装失败，尝试使用清华镜像源安装 PySide6 ...
    "%PY_EXE%" -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple PySide6
)

"%PY_EXE%" -c "import PySide6.QtWidgets"
if errorlevel 1 (
    echo.
    echo [错误] PySide6 加载失败，请查看上方报错信息（常见原因：缺少网络、权限或 VC++ 运行库）。
    pause
    exit /b 1
)

:launch_gui
for %%I in ("%PY_EXE%") do set "PY_DIR=%%~dpI"
set "PYW_EXE=%PY_DIR%pythonw.exe"

if exist "%PYW_EXE%" (
    start "" "%PYW_EXE%" "%~dp0gui.py" %*
) else (
    start "" "%PY_EXE%" "%~dp0gui.py" %*
)
exit /b 0

:check_py
if defined PY_WITH_QT exit /b 0
set "CAND=%~1"
set "IS_VENV=%~2"
if not defined CAND exit /b 0
if not exist "%CAND%" exit /b 0
echo "%CAND%" | findstr /i "WindowsApps" >nul
if not errorlevel 1 exit /b 0
"%CAND%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 exit /b 0
"%CAND%" -c "import PySide6.QtWidgets" >nul 2>nul
if not errorlevel 1 (
    set "PY_WITH_QT=%CAND%"
    exit /b 0
)
if not defined PY_FALLBACK (
    set "PY_FALLBACK=%CAND%"
    set "IN_LOCAL_VENV=%IS_VENV%"
)
exit /b 0

:no_python
echo [错误] 未在系统中找到可用的 Python 3（3.9 及以上）环境。
echo.
echo 请先安装 Python 3（建议勾选 "Add Python to PATH"），或确认原有 Python 路径后重新双击本脚本。
echo 若需要安装依赖，请在终端运行：pip install -r requirements.txt
echo.
pause
exit /b 1

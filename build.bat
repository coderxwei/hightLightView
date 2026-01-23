@echo off
chcp 65001 >nul
echo ========================================
echo HighLight Windows 构建脚本
echo ========================================
echo.

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请确保Python已安装并添加到PATH
    pause
    exit /b 1
)

REM 检查参数
if "%1"=="clean" (
    echo 清理构建目录...
    python build_windows.py --clean
    pause
    exit /b 0
)

if "%1"=="onefile" (
    echo 构建单文件EXE...
    python build_windows.py --onefile
    pause
    exit /b 0
)

if "%1"=="debug" (
    echo 调试模式构建...
    python build_windows.py --debug
    pause
    exit /b 0
)

REM 默认构建
echo 开始构建（文件夹模式）...
python build_windows.py

echo.
echo 构建完成！
echo 输出目录: dist\HighLight\
pause

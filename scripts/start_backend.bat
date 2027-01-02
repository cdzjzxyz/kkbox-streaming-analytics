@echo off
chcp 65001 >nul
echo ============================================
echo  KKBox Pulse - Spring Boot Backend Launcher
echo ============================================
echo.

if "%DEEPSEEK_API_KEY%"=="" (
    echo [INFO] DEEPSEEK_API_KEY is not set. AI assistant will run in local tool-routing fallback mode.
    echo        To enable live LLM: set DEEPSEEK_API_KEY=your_api_key
    echo.
)

cd /d "%~dp0..\backend"

echo [1/2] Compiling Spring Boot backend...
call mvn compile -q
if %errorlevel% neq 0 (
    echo [ERROR] Compilation failed. Please check the error logs above.
    pause
    exit /b 1
)
echo [OK] Compilation succeeded.
echo.

echo [2/2] Starting Spring Boot backend on port 8088...
call mvn spring-boot:run -DskipTests

pause

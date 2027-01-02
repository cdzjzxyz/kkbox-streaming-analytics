@echo off
chcp 65001 >nul
echo ============================================
echo  KKBox Pulse - Spring Boot Backend Launcher
echo ============================================
echo.

if "%LLM_API_KEY%"=="" if "%DEEPSEEK_API_KEY%"=="" (
    echo [INFO] LLM_API_KEY / DEEPSEEK_API_KEY not set in shell; FastAPI will auto-load root .env or use local tool-routing fallback.
    echo        To configure live LLM: copy .env.example .env and fill LLM_API_KEY / LLM_BASE_URL / LLM_MODEL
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

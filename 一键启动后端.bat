@echo off
chcp 65001 >nul
echo ============================================
echo  Spotify 后端编译启动脚本
echo ============================================
echo.

if "%DEEPSEEK_API_KEY%"=="" (
    echo [提示] 未检测到环境变量 DEEPSEEK_API_KEY，如需使用 AI 助手请先执行：
    echo        set DEEPSEEK_API_KEY=你的新密钥
    echo.
)

cd /d "%~dp0backend"

echo [1/2] 正在编译项目...
call mvn compile -q
if %errorlevel% neq 0 (
    echo [错误] 编译失败！请检查上方错误信息
    pause
    exit /b 1
)
echo [成功] 编译完成！
echo.

echo [2/2] 正在启动 Spring Boot 服务 (端口 8088)...
echo 请等待出现 "Started SpotifyAnalysisApplication" 字样...
echo 启动后请勿关闭本窗口！
echo ============================================
call mvn spring-boot:run -DskipTests

pause

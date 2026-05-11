@echo off
chcp 65001 >nul
echo ========================================
echo   countmov — 숫자 애니메이션 생성기
echo ========================================
echo.

cd /d "%~dp0"

:: 의존성 확인 및 설치
python -c "import flask, pydantic, PIL, numpy" 2>nul
if errorlevel 1 (
    echo 의존성 패키지 설치 중...
    pip install flask pydantic pillow numpy
    echo.
)

:: out 디렉토리 생성
if not exist "out" mkdir out

echo 서버 시작 중...
echo 브라우저에서 열기: http://localhost:7860
echo (종료: Ctrl+C)
echo.

python web\app.py
pause

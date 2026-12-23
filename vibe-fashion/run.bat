@echo off
chcp 65001 >nul
rem 이 파일이 있는 폴더(vibe-fashion)를 기준으로 실행합니다.
cd /d "%~dp0"

rem 가상환경이 없으면 새로 만들고 패키지를 설치합니다.
if not exist ".venv\Scripts\python.exe" (
    echo 가상환경을 생성합니다...
    python -m venv .venv || goto :error
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
)

echo VIBE-FASHION 서버를 시작합니다: http://127.0.0.1:5000
echo 종료하려면 Ctrl+C 를 누르세요.

rem 서버가 켜질 시간을 잠시 기다린 뒤 브라우저로 쇼핑몰을 엽니다.
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:5000"

".venv\Scripts\python.exe" -m flask --app app:create_app run
pause
exit /b

:error
echo 실행 준비 중 오류가 발생했습니다. Python 설치 여부를 확인하세요.
pause
exit /b 1

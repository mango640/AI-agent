@echo off
chcp 65001 > nul
cd /d "%~dp0"
if not exist .venv (
  py -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
echo.
echo .env 파일에 GEMINI_API_KEY를 입력한 뒤 서버를 실행해.
pause
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

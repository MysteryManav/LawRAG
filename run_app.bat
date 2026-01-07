@echo off
echo Starting LawRAG Local Environment...

echo Killing existing processes...
taskkill /F /IM node.exe /T >nul 2>&1
taskkill /F /IM python.exe /T >nul 2>&1

echo Starting Backend...
start "LawRAG Backend" cmd /k "cd backend && venv\Scripts\activate && python -m uvicorn app.main:app --reload --port 8000"

echo Starting Frontend...
start "LawRAG Frontend" cmd /k "cd frontend && npm run dev"

echo Done. Check the new windows.
pause

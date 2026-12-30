@echo off
cd /d "%~dp0"
echo Starting ComplaintLens. The page opens by itself in about 20 seconds.
echo Keep this window open. Press Ctrl+C to stop.
start "" /min powershell -NoProfile -Command "for($i=0;$i -lt 120;$i++){try{Invoke-WebRequest http://127.0.0.1:8000/api/overview -UseBasicParsing -TimeoutSec 2|Out-Null;Start-Process http://127.0.0.1:8000;break}catch{Start-Sleep 1}}"
uv run --no-sync uvicorn complaintlens.api:app --port 8000
pause

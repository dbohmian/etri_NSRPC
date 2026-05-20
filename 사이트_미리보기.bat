@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo ========================================
echo  ETRI 주간동향 아카이브 - 로컬 미리보기
echo ========================================
echo.
echo 브라우저가 자동으로 열립니다...
echo (이 검은 창은 닫지 마세요. 닫으면 서버가 종료됩니다.)
echo.
start "" "http://localhost:8765/"
python -m http.server 8765
pause

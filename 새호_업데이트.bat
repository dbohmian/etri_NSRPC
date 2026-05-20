@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo.
echo ===============================================
echo  ETRI 주간동향 아카이브 - 새 호 업데이트
echo ===============================================
echo.
echo  이 작업은 다음을 자동으로 수행합니다:
echo    1. 상위 폴더의 모든 PDF 를 reports/ 로 복사
echo    2. PDF 를 파싱해 briefs.json / weekly_focus.json 갱신
echo    3. 다음에 할 일 안내
echo.
echo  사용 전 확인:
echo    - 새 PDF 가 상위 폴더 (웹사이트-주간동향) 에 들어있어야 합니다.
echo.
pause

echo.
echo [1/3] PDF 복사 중...
xcopy /Y /Q "..\*.pdf" "reports\" >nul
if errorlevel 1 (
  echo   복사 실패! 경로를 확인하세요.
  goto end
)
for /f %%i in ('dir /b "reports\*.pdf" ^| find /c /v ""') do set PDF_CNT=%%i
echo   reports\ 에 PDF %PDF_CNT% 개 준비됨

echo.
echo [2/3] PDF 파싱 중... (수십 초 걸릴 수 있습니다)
python "_tools\parse_pdfs.py"
if errorlevel 1 (
  echo.
  echo   파싱 실패! 아래를 확인하세요:
  echo    - Python 이 설치되어 있는지 (python --version)
  echo    - pdfplumber 가 설치되어 있는지 (pip install pdfplumber)
  goto end
)

echo.
echo [3/3] 완료!
echo.
echo ===============================================
echo  다음 단계:
echo ===============================================
echo.
echo  로컬에서 미리보기:
echo    → "사이트_미리보기.bat" 더블클릭
echo.
echo  GitHub Pages 에 반영:
echo    → GitHub Desktop 또는 웹에서 다음 파일들을 commit/push:
echo       - data\briefs.json
echo       - data\weekly_focus.json
echo       - reports\ 폴더의 새 PDF 들
echo.
echo  자세한 내용은 README.md 참조
echo.

:end
pause
endlocal

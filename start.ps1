# Esti-Loader 로컬 실행 스크립트
Write-Host "Esti-Loader 시작 중..." -ForegroundColor Cyan

# 백엔드 가상환경 설정 및 실행
Set-Location backend
if (-not (Test-Path "venv")) {
    Write-Host "가상환경 생성 중..." -ForegroundColor Yellow
    python -m venv venv
}
& .\venv\Scripts\Activate.ps1
Write-Host "패키지 설치 중..." -ForegroundColor Yellow
pip install -r requirements.txt -q

Write-Host "Mock 데이터 시드 중..." -ForegroundColor Yellow
python -m data.seed_mock

Write-Host "백엔드 서버 시작 (http://localhost:8000)" -ForegroundColor Green
Start-Process powershell -ArgumentList "-Command", "cd '$PWD'; .\venv\Scripts\Activate.ps1; uvicorn app.main:app --reload --port 8000"

# 프론트엔드 실행
Set-Location ..\frontend
Write-Host "프론트엔드 패키지 설치 중..." -ForegroundColor Yellow
npm install

Write-Host "프론트엔드 서버 시작 (http://localhost:3000)" -ForegroundColor Green
Start-Process powershell -ArgumentList "-Command", "cd '$PWD'; npm run dev"

Set-Location ..
Write-Host ""
Write-Host "✅ 실행 완료!" -ForegroundColor Green
Write-Host "   백엔드 API: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "   프론트엔드: http://localhost:3000" -ForegroundColor Cyan
Write-Host "   테스트 계정: estimator@esti-loader.com / test1234" -ForegroundColor Yellow

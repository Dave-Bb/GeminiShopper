@echo off
REM =============================================================================
REM GeminiShop Cloud Deployment Script
REM Deploys the ADK research backend to Google Cloud Run
REM =============================================================================

set SERVICE_NAME=geminishop-research
set REGION=us-central1
set MEMORY=1Gi

echo.
echo ========================================
echo  GeminiShop Cloud Deployment
echo ========================================
echo.
echo Service: %SERVICE_NAME%
echo Region:  %REGION%
echo Memory:  %MEMORY%
echo.

REM Check if gcloud is installed
where gcloud >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: gcloud CLI not found
    echo Please install: https://cloud.google.com/sdk/docs/install
    pause
    exit /b 1
)

REM Check if API key is set
if "%GOOGLE_API_KEY%"=="" (
    echo ERROR: GOOGLE_API_KEY environment variable not set
    echo Please set it in your .env file or system environment
    pause
    exit /b 1
)

echo Deploying to Cloud Run...
echo.

cd cloud

gcloud run deploy %SERVICE_NAME% ^
    --source . ^
    --region %REGION% ^
    --allow-unauthenticated ^
    --memory %MEMORY% ^
    --timeout 60 ^
    --set-env-vars GOOGLE_API_KEY=%GOOGLE_API_KEY% ^
    --max-instances 10

cd ..

echo.
echo ========================================
echo  Deployment Complete!
echo ========================================
echo.
echo Your service URL will be shown above.
echo Copy it and save it in your .env file as CLOUD_RUN_URL
echo.
echo Test it:
echo   curl https://YOUR-SERVICE-URL/health
echo.
pause

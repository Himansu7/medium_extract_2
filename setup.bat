@echo off
echo Installing Python dependencies...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Trying python3...
    python3 -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo Trying py launcher...
        py -m pip install -r requirements.txt
    )
)

echo.
echo Installing Playwright browsers...
python -m playwright install chromium
if %errorlevel% neq 0 (
    python3 -m playwright install chromium
    if %errorlevel% neq 0 (
        py -m playwright install chromium
    )
)

echo.
echo Setup complete!
pause


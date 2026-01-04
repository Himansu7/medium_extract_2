@echo off
echo Running Medium Publication Scraper...
echo.
python main.py
if %errorlevel% neq 0 (
    echo Trying python3...
    python3 main.py
    if %errorlevel% neq 0 (
        echo Trying py launcher...
        py main.py
    )
)
pause


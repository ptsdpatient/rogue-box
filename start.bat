@echo off

REM Create venv if it doesn't exist
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate venv
call venv\Scripts\activate

REM Install dependencies if not installed
if not exist venv\installed.flag (
    echo Installing dependencies...
    python -m pip install --upgrade pip
    pip install numpy==1.26.4 opencv-python pillow mediapipe==0.10.9
    echo done > venv\installed.flag
)

REM Run the app
echo Running app...
python main.py

pause
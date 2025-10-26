@echo off
echo ESP32-CAM-MB Branch Detection Deployment
echo ======================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.7+ and try again
    pause
    exit /b 1
)

REM Check if model file exists
if not exist "runs\detect\train3\weights\best.pt" (
    echo Error: Model file not found!
    echo Expected: runs\detect\train3\weights\best.pt
    echo Please make sure you have trained your model first
    pause
    exit /b 1
)

echo Converting your trained model for ESP32-CAM-MB...
echo.

REM Run the deployment script
python esp32_cam_deployment.py --model "runs\detect\train3\weights\best.pt"

if errorlevel 1 (
    echo.
    echo Error: Deployment failed!
    pause
    exit /b 1
)

echo.
echo ======================================
echo Deployment completed successfully!
echo ======================================
echo.
echo Files created in 'esp32_deployment' folder:
echo - esp32_branch_detector.ino (Arduino sketch)
echo - model_data.h (Model as C array)
echo - branch_detector.tflite (Optimized model)
echo - SETUP_INSTRUCTIONS.md (Setup guide)
echo - ESP32_CAM_Deployment.zip (Complete package)
echo.
echo Next steps:
echo 1. Open Arduino IDE
echo 2. Install ESP32 board package
echo 3. Install required libraries
echo 4. Open esp32_branch_detector.ino
echo 5. Update WiFi credentials
echo 6. Upload to your ESP32-CAM-MB module
echo.
echo For detailed instructions, see SETUP_INSTRUCTIONS.md
echo.
pause

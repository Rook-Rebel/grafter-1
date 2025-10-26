# 🚀 Quick Start: ESP32-CAM-MB Branch Detection

## Prerequisites
- ✅ Trained YOLOv8 model (`runs/detect/train3/weights/best.pt`)
- ✅ ESP32-CAM-MB module (AI-Thinker ESP32-CAM)
- ✅ USB cable
- ✅ WiFi network (2.4GHz)

## One-Click Deployment

### Windows:
```bash
# Double-click this file:
deploy_to_esp32.bat
```

### Linux/Mac:
```bash
# Run this command:
python esp32_cam_deployment.py --model "runs/detect/train3/weights/best.pt"
```

## What This Does:
1. **Converts** your YOLOv8 model to TensorFlow Lite (optimized for ESP32)
2. **Generates** Arduino code for ESP32-CAM-MB
3. **Creates** web interface with Georgian text "გადაჭერი აქ"
4. **Packages** everything for easy deployment

## Generated Files:
- `esp32_branch_detector.ino` - Arduino sketch
- `model_data.h` - Your model as C array
- `branch_detector.tflite` - Optimized model
- `SETUP_INSTRUCTIONS.md` - Detailed setup guide
- `ESP32_CAM_Deployment.zip` - Complete package

## Next Steps:

### 1. Install Arduino IDE
- Download from: https://www.arduino.cc/en/software
- Install ESP32 board package (see SETUP_INSTRUCTIONS.md)

### 2. Install Required Libraries
In Arduino IDE: **Tools > Manage Libraries**
- ArduinoJson (by Benoit Blanchon)
- WebServer (by ESP32 Community)
- ESP32 Camera (by Espressif)

### 3. Configure ESP32-CAM-MB
- Board: "ESP32 Wrover Module"
- Partition Scheme: "Huge APP (3MB No OTA/1MB SPIFFS)"
- PSRAM: "Enabled"
- Flash Size: "4MB (32Mb)"

### 4. Upload Code
1. Open `esp32_branch_detector.ino` in Arduino IDE
2. Update WiFi credentials:
   ```cpp
   const char* ssid = "YOUR_WIFI_SSID";
   const char* password = "YOUR_WIFI_PASSWORD";
   ```
3. Connect ESP32-CAM-MB via USB
4. Hold BOOT button, press RESET, release BOOT
5. Click Upload in Arduino IDE

### 5. Access Web Interface
1. Open Serial Monitor (115200 baud)
2. Note the IP address (e.g., 192.168.1.100)
3. Open browser: `http://[IP_ADDRESS]`
4. See your branch detector in action! 🌿

## Features:
- 📹 **Live Camera Stream** - Real-time video feed
- 🔍 **Branch Detection** - AI-powered detection
- 🌐 **Web Interface** - Beautiful Georgian-themed UI
- 📱 **Mobile Friendly** - Works on phones/tablets
- ⚡ **Real-time** - Fast detection and display

## Troubleshooting:
- **Upload fails?** Hold BOOT button during upload
- **WiFi issues?** Check 2.4GHz network, correct credentials
- **Camera not working?** Check connections, try different USB port
- **Web interface not loading?** Check IP address, same network

## Need Help?
See `SETUP_INSTRUCTIONS.md` for detailed troubleshooting and advanced configuration.

---
**Ready to deploy?** Run `deploy_to_esp32.bat` (Windows) or the Python command above! 🚀

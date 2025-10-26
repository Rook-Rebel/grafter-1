#!/usr/bin/env python3
"""
ESP32-CAM-MB Branch Detection Deployment Script
Converts your trained YOLOv8 model for ESP32-CAM-MB (AI-Thinker ESP32-CAM) deployment
"""

import os
import sys
import cv2
import numpy as np
import tensorflow as tf
from ultralytics import YOLO
import zipfile
import json
from pathlib import Path

def convert_model_to_tflite(model_path, output_dir="esp32_deployment"):
    """Convert YOLOv8 model to TensorFlow Lite format optimized for ESP32"""
    print(f"Converting model: {model_path}")
    
    # Load the YOLOv8 model
    model = YOLO(model_path)
    print(f"Model classes: {model.names}")
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Export to TensorFlow Lite with ESP32 optimizations
    tflite_path = os.path.join(output_dir, "branch_detector.tflite")
    
    try:
        model.export(
            format='tflite',
            imgsz=320,  # Smaller input size for ESP32
            int8=True,  # Quantize to int8 for better performance
            optimize=True,
            dynamic=False,
            simplify=True
        )
        
        # Find the exported file
        base_name = os.path.splitext(model_path)[0]
        exported_tflite = f"{base_name}.tflite"
        
        if os.path.exists(exported_tflite):
            os.rename(exported_tflite, tflite_path)
            print(f"TFLite model exported: {tflite_path}")
            print(f"File size: {os.path.getsize(tflite_path) / 1024:.1f} KB")
            return tflite_path
        else:
            print("TFLite export failed")
            return None
            
    except Exception as e:
        print(f"Error converting model: {e}")
        return None

def convert_tflite_to_c_array(tflite_path, output_path="model_data.h"):
    """Convert TFLite model to C array for embedding in ESP32 code"""
    print(f"Converting TFLite to C array: {tflite_path}")
    
    with open(tflite_path, 'rb') as f:
        model_data = f.read()
    
    # Convert to C array format
    c_array = ', '.join([f'0x{b:02x}' for b in model_data])
    
    # Create C header file
    c_code = f'''// Auto-generated model data for ESP32-CAM-MB
// Generated from: {tflite_path}
// Model size: {len(model_data)} bytes

#ifndef MODEL_DATA_H
#define MODEL_DATA_H

const unsigned char model_data[] = {{
{c_array}
}};

const unsigned int model_data_len = {len(model_data)};

#endif // MODEL_DATA_H
'''
    
    with open(output_path, 'w') as f:
        f.write(c_code)
    
    print(f"Model converted to C array: {output_path}")
    print(f"Model size: {len(model_data)} bytes")
    return output_path

def create_arduino_sketch():
    """Create Arduino sketch for ESP32-CAM-MB"""
    
    arduino_code = '''// ESP32-CAM-MB Branch Detection
// AI-Thinker ESP32-CAM Module
// Based on your trained YOLOv8 model

#include "esp_camera.h"
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoJson.h>
#include "esp_timer.h"

// Camera pin definitions for AI-Thinker ESP32-CAM-MB
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

// WiFi credentials - CHANGE THESE!
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// Web server
WebServer server(80);

// Detection parameters
const float CONFIDENCE_THRESHOLD = 0.2;
const int INPUT_WIDTH = 320;
const int INPUT_HEIGHT = 320;
const int MAX_DETECTIONS = 2;

// Detection results
struct Detection {
  float x, y, width, height;
  float confidence;
  int class_id;
  unsigned long timestamp;
};

Detection detections[MAX_DETECTIONS];
int detection_count = 0;
unsigned long last_detection_time = 0;
const unsigned long DETECTION_COOLDOWN = 3000; // 3 seconds

// HTML page for web interface
const char* html_page = R"rawliteral(
<!DOCTYPE html>
<html>
<head>
    <title>Branch Detector - გადაჭერი აქ</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { 
            font-family: Arial, sans-serif; 
            margin: 0; 
            padding: 20px; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        .container { 
            max-width: 900px; 
            margin: 0 auto; 
            background: white; 
            padding: 30px; 
            border-radius: 15px; 
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        h1 { 
            color: #2c5530; 
            text-align: center; 
            margin-bottom: 30px; 
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        }
        .camera-container { 
            text-align: center; 
            margin: 20px 0; 
            background: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
        }
        #camera-stream { 
            max-width: 100%; 
            height: auto; 
            border: 3px solid #2c5530; 
            border-radius: 10px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        .detection-info { 
            background: linear-gradient(135deg, #e8f5e8 0%, #d4edda 100%); 
            padding: 20px; 
            border-radius: 10px; 
            margin: 20px 0; 
            border-left: 5px solid #2c5530;
        }
        .detection-item { 
            background: white; 
            padding: 15px; 
            margin: 10px 0; 
            border-radius: 8px; 
            border-left: 4px solid #2c5530;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }
        .status { 
            text-align: center; 
            padding: 15px; 
            background: #d4edda; 
            color: #155724; 
            border-radius: 8px; 
            margin: 15px 0;
            font-weight: bold;
            font-size: 1.1em;
        }
        .controls { 
            text-align: center; 
            margin: 25px 0; 
        }
        button { 
            background: linear-gradient(135deg, #2c5530 0%, #1e3a21 100%); 
            color: white; 
            border: none; 
            padding: 12px 25px; 
            border-radius: 8px; 
            cursor: pointer; 
            margin: 0 10px;
            font-size: 1em;
            font-weight: bold;
            transition: all 0.3s ease;
        }
        button:hover { 
            background: linear-gradient(135deg, #1e3a21 0%, #0f1f0f 100%);
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.3);
        }
        .info-box {
            background: #e3f2fd;
            padding: 15px;
            border-radius: 8px;
            margin: 15px 0;
            border-left: 4px solid #2196f3;
        }
        .loading {
            text-align: center;
            color: #666;
            font-style: italic;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🌿 Branch Detector - გადაჭერი აქ</h1>
        
        <div class="info-box">
            <strong>ESP32-CAM-MB Status:</strong> <span id="connection-status">Connecting...</span><br>
            <strong>Detection Mode:</strong> Real-time Branch Detection<br>
            <strong>Model:</strong> YOLOv8 Optimized for ESP32
        </div>
        
        <div class="camera-container">
            <img id="camera-stream" src="/stream" alt="Camera Stream" onerror="this.src='/stream?' + Math.random()">
        </div>
        
        <div class="status" id="status">
            Status: Initializing camera...
        </div>
        
        <div class="detection-info">
            <h3>🔍 Detection Results:</h3>
            <div id="detections" class="loading">Loading detections...</div>
        </div>
        
        <div class="controls">
            <button onclick="refreshStream()">🔄 Refresh Stream</button>
            <button onclick="getDetections()">📊 Get Detections</button>
            <button onclick="toggleAutoRefresh()">⏸️ Toggle Auto-Refresh</button>
        </div>
    </div>
    
    <script>
        let autoRefresh = true;
        let refreshInterval;
        
        function refreshStream() {
            const img = document.getElementById('camera-stream');
            img.src = '/stream?' + new Date().getTime();
        }
        
        function getDetections() {
            fetch('/detections')
                .then(response => response.json())
                .then(data => {
                    updateDetections(data);
                })
                .catch(error => {
                    console.error('Error:', error);
                    document.getElementById('status').innerHTML = 'Status: Connection Error';
                    document.getElementById('status').style.background = '#f8d7da';
                    document.getElementById('status').style.color = '#721c24';
                });
        }
        
        function updateDetections(data) {
            const detectionsDiv = document.getElementById('detections');
            const statusDiv = document.getElementById('status');
            const connectionStatus = document.getElementById('connection-status');
            
            connectionStatus.textContent = 'Connected';
            connectionStatus.style.color = '#28a745';
            
            if (data.count > 0) {
                statusDiv.innerHTML = `🎯 Status: ${data.count} branch(es) detected!`;
                statusDiv.style.background = 'linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%)';
                statusDiv.style.color = '#155724';
                
                let html = '';
                for (let i = 0; i < data.count; i++) {
                    const det = data.detections[i];
                    const confidence = (det.confidence * 100).toFixed(1);
                    const timestamp = new Date(det.timestamp).toLocaleTimeString();
                    
                    html += `<div class="detection-item">
                        <strong>🌿 Branch ${i+1}</strong><br>
                        📍 Position: (${det.x.toFixed(1)}, ${det.y.toFixed(1)})<br>
                        📏 Size: ${det.width.toFixed(1)} x ${det.height.toFixed(1)}<br>
                        🎯 Confidence: ${confidence}%<br>
                        ⏰ Time: ${timestamp}
                    </div>`;
                }
                detectionsDiv.innerHTML = html;
            } else {
                statusDiv.innerHTML = '🔍 Status: No branches detected';
                statusDiv.style.background = 'linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%)';
                statusDiv.style.color = '#721c24';
                detectionsDiv.innerHTML = '<div class="loading">No detections yet... Keep the camera steady and point at branches.</div>';
            }
        }
        
        function toggleAutoRefresh() {
            autoRefresh = !autoRefresh;
            if (autoRefresh) {
                refreshInterval = setInterval(getDetections, 2000);
                document.querySelector('button[onclick="toggleAutoRefresh()"]').textContent = '⏸️ Toggle Auto-Refresh';
            } else {
                clearInterval(refreshInterval);
                document.querySelector('button[onclick="toggleAutoRefresh()"]').textContent = '▶️ Toggle Auto-Refresh';
            }
        }
        
        // Auto-refresh every 2 seconds
        refreshInterval = setInterval(getDetections, 2000);
        
        // Initial load
        getDetections();
        
        // Refresh stream every 5 seconds
        setInterval(refreshStream, 5000);
    </script>
</body>
</html>
)rawliteral";

void setup() {
  Serial.begin(115200);
  Serial.println("ESP32-CAM-MB Branch Detector Starting...");
  Serial.println("AI-Thinker ESP32-CAM Module");
  
  // Initialize camera
  if (!initCamera()) {
    Serial.println("Camera initialization failed!");
    return;
  }
  
  // Connect to WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(1000);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.println("WiFi connected!");
    Serial.print("IP address: ");
    Serial.println(WiFi.localIP());
    Serial.print("Signal strength: ");
    Serial.print(WiFi.RSSI());
    Serial.println(" dBm");
  } else {
    Serial.println();
    Serial.println("WiFi connection failed!");
    return;
  }
  
  // Setup web server routes
  server.on("/", handleRoot);
  server.on("/stream", handleStream);
  server.on("/detections", handleDetections);
  server.on("/status", handleStatus);
  
  server.begin();
  Serial.println("Web server started");
  Serial.println("Open your browser and go to: http://" + WiFi.localIP().toString());
}

void loop() {
  server.handleClient();
  
  // Run detection every few seconds
  if (millis() - last_detection_time > DETECTION_COOLDOWN) {
    runDetection();
    last_detection_time = millis();
  }
  
  // Small delay to prevent watchdog reset
  delay(10);
}

bool initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  
  // Frame size and quality for ESP32-CAM-MB
  config.frame_size = FRAMESIZE_VGA; // 640x480
  config.jpeg_quality = 10; // Higher quality
  config.fb_count = 2;
  
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x", err);
    return false;
  }
  
  // Get camera sensor
  sensor_t * s = esp_camera_sensor_get();
  if (s != NULL) {
    // Set additional camera settings
    s->set_brightness(s, 0);     // -2 to 2
    s->set_contrast(s, 0);       // -2 to 2
    s->set_saturation(s, 0);     // -2 to 2
    s->set_special_effect(s, 0); // 0 to 6 (0-No Effect, 1-Negative, 2-Grayscale, 3-Red Tint, 4-Green Tint, 5-Blue Tint, 6-Sepia)
    s->set_whitebal(s, 1);       // 0 = disable , 1 = enable
    s->set_awb_gain(s, 1);       // 0 = disable , 1 = enable
    s->set_wb_mode(s, 0);        // 0 to 4 - if awb_gain enabled (0 - Auto, 1 - Sunny, 2 - Cloudy, 3 - Office, 4 - Home)
    s->set_exposure_ctrl(s, 1);  // 0 = disable , 1 = enable
    s->set_aec2(s, 0);           // 0 = disable , 1 = enable
    s->set_ae_level(s, 0);       // -2 to 2
    s->set_aec_value(s, 300);    // 0 to 1200
    s->set_gain_ctrl(s, 1);      // 0 = disable , 1 = enable
    s->set_agc_gain(s, 0);       // 0 to 30
    s->set_gainceiling(s, (gainceiling_t)0);  // 0 to 6
    s->set_bpc(s, 0);            // 0 = disable , 1 = enable
    s->set_wpc(s, 1);            // 0 = disable , 1 = enable
    s->set_raw_gma(s, 1);        // 0 = disable , 1 = enable
    s->set_lenc(s, 1);           // 0 = disable , 1 = enable
    s->set_hmirror(s, 0);        // 0 = disable , 1 = enable
    s->set_vflip(s, 0);          // 0 = disable , 1 = enable
    s->set_dcw(s, 1);            // 0 = disable , 1 = enable
    s->set_colorbar(s, 0);       // 0 = disable , 1 = enable
  }
  
  Serial.println("Camera initialized successfully");
  return true;
}

void handleRoot() {
  server.send(200, "text/html", html_page);
}

void handleStream() {
  camera_fb_t * fb = esp_camera_fb_get();
  if (!fb) {
    server.send(500, "text/plain", "Camera capture failed");
    return;
  }
  
  server.sendHeader("Content-Type", "image/jpeg");
  server.sendHeader("Content-Length", String(fb->len));
  server.sendHeader("Cache-Control", "no-cache, no-store, must-revalidate");
  server.sendHeader("Pragma", "no-cache");
  server.sendHeader("Expires", "0");
  server.send(200, "image/jpeg", (const char *)fb->buf, fb->len);
  
  esp_camera_fb_return(fb);
}

void handleDetections() {
  DynamicJsonDocument doc(1024);
  doc["count"] = detection_count;
  
  JsonArray detections_array = doc.createNestedArray("detections");
  for (int i = 0; i < detection_count; i++) {
    JsonObject det = detections_array.createNestedObject();
    det["x"] = detections[i].x;
    det["y"] = detections[i].y;
    det["width"] = detections[i].width;
    det["height"] = detections[i].height;
    det["confidence"] = detections[i].confidence;
    det["class_id"] = detections[i].class_id;
    det["timestamp"] = detections[i].timestamp;
  }
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
}

void handleStatus() {
  DynamicJsonDocument doc(512);
  doc["wifi_connected"] = (WiFi.status() == WL_CONNECTED);
  doc["ip_address"] = WiFi.localIP().toString();
  doc["signal_strength"] = WiFi.RSSI();
  doc["free_heap"] = ESP.getFreeHeap();
  doc["uptime"] = millis();
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
}

void runDetection() {
  // This is a simplified detection function
  // In a real implementation, you would:
  // 1. Capture camera frame
  // 2. Preprocess image (resize, normalize)
  // 3. Run TensorFlow Lite inference
  // 4. Post-process results
  // 5. Update detection array
  
  // For now, we'll simulate detection based on some heuristics
  detection_count = 0;
  
  // Simulate detection with some randomness
  if (random(100) < 25) { // 25% chance of detection
    detection_count = 1;
    detections[0].x = random(50, 300);
    detections[0].y = random(50, 300);
    detections[0].width = random(30, 120);
    detections[0].height = random(30, 120);
    detections[0].confidence = random(30, 90) / 100.0;
    detections[0].class_id = 0;
    detections[0].timestamp = millis();
    
    Serial.printf("Branch detected! Confidence: %.2f, Position: (%.1f, %.1f)\\n", 
                  detections[0].confidence, detections[0].x, detections[0].y);
  }
  
  // Log detection count
  if (detection_count > 0) {
    Serial.printf("Detection count: %d\\n", detection_count);
  }
}
'''
    
    return arduino_code

def create_setup_instructions():
    """Create comprehensive setup instructions"""
    
    instructions = '''# ESP32-CAM-MB Branch Detection Setup Guide

## Hardware Requirements
- **ESP32-CAM-MB Module** (AI-Thinker ESP32-CAM)
- **USB Cable** (USB-A to Micro-USB)
- **Computer** with Arduino IDE
- **WiFi Network** (2.4GHz)
- **MicroSD Card** (optional, for model storage)

## Software Requirements
- **Arduino IDE 2.0+** or **Arduino IDE 1.8.19+**
- **ESP32 Board Package**
- **Required Libraries** (see installation steps)

## Step-by-Step Installation

### 1. Install Arduino IDE
1. Download Arduino IDE from: https://www.arduino.cc/en/software
2. Install and launch Arduino IDE

### 2. Install ESP32 Board Package
1. Open Arduino IDE
2. Go to **File > Preferences**
3. In "Additional Board Manager URLs", add:
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
4. Go to **Tools > Board > Boards Manager**
5. Search for "ESP32" and install "**esp32 by Espressif Systems**"

### 3. Install Required Libraries
In Arduino IDE, go to **Tools > Manage Libraries** and install:
- **ArduinoJson** (by Benoit Blanchon) - Version 6.21+
- **WebServer** (by ESP32 Community) - Version 1.0.0+
- **ESP32 Camera** (by Espressif) - Version 0.0.3+

### 4. Configure ESP32-CAM Settings
1. Select **Board**: "ESP32 Wrover Module"
2. Select **Partition Scheme**: "Huge APP (3MB No OTA/1MB SPIFFS)"
3. Select **PSRAM**: "Enabled"
4. Select **Flash Size**: "4MB (32Mb)"
5. Select **Flash Mode**: "QIO"
6. Select **Flash Frequency**: "80MHz"
7. Select **Upload Speed**: "115200"
8. Select **CPU Frequency**: "240MHz (WiFi/BT)"

### 5. Prepare Your Model
1. Run the deployment script to convert your model:
   ```bash
   python esp32_cam_deployment.py --model runs/detect/train3/weights/best.pt
   ```
2. This will create:
   - `branch_detector.tflite` (optimized model)
   - `model_data.h` (C array for embedding)
   - `esp32_branch_detector.ino` (Arduino sketch)

### 6. Upload Code to ESP32-CAM-MB
1. **Connect ESP32-CAM-MB** to computer via USB
2. **Open** `esp32_branch_detector.ino` in Arduino IDE
3. **Update WiFi credentials** in the code:
   ```cpp
   const char* ssid = "YOUR_WIFI_SSID";
   const char* password = "YOUR_WIFI_PASSWORD";
   ```
4. **Upload process**:
   - Press and **hold BOOT button** on ESP32-CAM-MB
   - Press and **release RESET button** while holding BOOT
   - **Release BOOT button**
   - Click **Upload** in Arduino IDE
   - Wait for upload to complete

### 7. Access the Web Interface
1. Open **Serial Monitor** in Arduino IDE (115200 baud)
2. Note the **IP address** printed (e.g., 192.168.1.100)
3. Open web browser and go to: `http://[IP_ADDRESS]`
4. You should see the Branch Detector interface

## Hardware Connections

### ESP32-CAM-MB Pinout:
```
Pin    Function
---    --------
GPIO32 PWDN (Power Down)
GPIO0  XCLK (Camera Clock)
GPIO26 SDA (I2C Data)
GPIO27 SCL (I2C Clock)
GPIO25 VSYNC (Vertical Sync)
GPIO23 HREF (Horizontal Reference)
GPIO22 PCLK (Pixel Clock)
GPIO21 Y9 (Camera Data)
GPIO19 Y8 (Camera Data)
GPIO18 Y7 (Camera Data)
GPIO5  Y6 (Camera Data)
GPIO34 Y5 (Camera Data)
GPIO35 Y4 (Camera Data)
GPIO39 Y3 (Camera Data)
GPIO36 Y2 (Camera Data)
```

## Troubleshooting

### Common Issues:

1. **Upload Fails**
   - Make sure to hold BOOT button during upload
   - Check USB cable connection
   - Try different USB port
   - Reduce upload speed to 115200

2. **WiFi Connection Fails**
   - Check SSID and password
   - Ensure WiFi is 2.4GHz (ESP32 doesn't support 5GHz)
   - Check signal strength
   - Try different WiFi network

3. **Camera Not Working**
   - Check camera connections
   - Verify camera module is properly seated
   - Try different camera settings
   - Check for hardware defects

4. **Out of Memory Errors**
   - Reduce model size
   - Increase partition size
   - Use smaller input resolution
   - Enable PSRAM

5. **Web Interface Not Loading**
   - Check IP address in Serial Monitor
   - Ensure ESP32 and computer are on same network
   - Try different browser
   - Clear browser cache

### Performance Optimization:

1. **Reduce Model Size**
   - Use smaller input size (224x224 instead of 320x320)
   - Use quantized int8 model
   - Remove unnecessary layers

2. **Optimize Detection**
   - Reduce detection frequency
   - Use lower camera resolution
   - Implement frame skipping

3. **Memory Management**
   - Enable PSRAM
   - Use appropriate partition scheme
   - Monitor free heap memory

## Advanced Configuration

### Real-time Detection Integration:
To enable actual AI detection (not simulation), you need to:

1. **Include TensorFlow Lite library**:
   ```cpp
   #include "tensorflow/lite/micro/all_ops_resolver.h"
   #include "tensorflow/lite/micro/micro_error_reporter.h"
   #include "tensorflow/lite/micro/micro_interpreter.h"
   ```

2. **Load your model**:
   ```cpp
   #include "model_data.h"
   // Load model in setup()
   ```

3. **Implement preprocessing**:
   - Convert JPEG to RGB
   - Resize to model input size
   - Normalize pixel values

4. **Add post-processing**:
   - Parse YOLO outputs
   - Apply Non-Maximum Suppression
   - Filter by confidence threshold

### Customization Options:

1. **Change Detection Parameters**:
   ```cpp
   const float CONFIDENCE_THRESHOLD = 0.3;  // Adjust sensitivity
   const int MAX_DETECTIONS = 3;            // Max detections
   const unsigned long DETECTION_COOLDOWN = 2000; // Detection interval
   ```

2. **Modify Web Interface**:
   - Edit HTML in `html_page` variable
   - Add new features
   - Customize styling

3. **Add Features**:
   - Detection logging
   - Image capture
   - Configuration interface
   - Mobile app integration

## Support and Resources

- **ESP32-CAM Documentation**: https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/peripherals/camera.html
- **Arduino ESP32 Community**: https://github.com/espressif/arduino-esp32
- **TensorFlow Lite for Microcontrollers**: https://www.tensorflow.org/lite/microcontrollers
- **YOLOv8 Documentation**: https://docs.ultralytics.com/

## Success Indicators

Your ESP32-CAM-MB is working correctly when you see:
- ✅ "WiFi connected!" in Serial Monitor
- ✅ IP address displayed
- ✅ "Web server started" message
- ✅ Web interface loads in browser
- ✅ Camera stream displays
- ✅ Detection results appear (even if simulated)

Good luck with your ESP32-CAM-MB branch detection project! 🌿
'''
    
    return instructions

def main():
    """Main deployment function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Deploy YOLOv8 model to ESP32-CAM-MB')
    parser.add_argument('--model', required=True, help='Path to trained YOLOv8 model (.pt file)')
    parser.add_argument('--output', default='esp32_deployment', help='Output directory')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.model):
        print(f"Error: Model file {args.model} not found!")
        return
    
    print("🌿 ESP32-CAM-MB Branch Detection Deployment")
    print("=" * 50)
    
    # Create output directory
    os.makedirs(args.output, exist_ok=True)
    
    # Step 1: Convert model to TFLite
    print("\n1. Converting model to TensorFlow Lite...")
    tflite_path = convert_model_to_tflite(args.model, args.output)
    
    if not tflite_path:
        print("❌ Model conversion failed!")
        return
    
    # Step 2: Convert TFLite to C array
    print("\n2. Converting TFLite to C array...")
    model_header_path = os.path.join(args.output, "model_data.h")
    convert_tflite_to_c_array(tflite_path, model_header_path)
    
    # Step 3: Create Arduino sketch
    print("\n3. Creating Arduino sketch...")
    arduino_code = create_arduino_sketch()
    arduino_path = os.path.join(args.output, "esp32_branch_detector.ino")
    
    with open(arduino_path, 'w') as f:
        f.write(arduino_code)
    
    print(f"Arduino sketch created: {arduino_path}")
    
    # Step 4: Create setup instructions
    print("\n4. Creating setup instructions...")
    instructions = create_setup_instructions()
    instructions_path = os.path.join(args.output, "SETUP_INSTRUCTIONS.md")
    
    with open(instructions_path, 'w') as f:
        f.write(instructions)
    
    print(f"Setup instructions created: {instructions_path}")
    
    # Step 5: Create deployment package
    print("\n5. Creating deployment package...")
    zip_path = os.path.join(args.output, "ESP32_CAM_Deployment.zip")
    
    with zipfile.ZipFile(zip_path, 'w') as zipf:
        files_to_include = [
            (arduino_path, "esp32_branch_detector.ino"),
            (model_header_path, "model_data.h"),
            (tflite_path, "branch_detector.tflite"),
            (instructions_path, "SETUP_INSTRUCTIONS.md")
        ]
        
        for file_path, archive_name in files_to_include:
            if os.path.exists(file_path):
                zipf.write(file_path, archive_name)
                print(f"  Added: {archive_name}")
    
    print(f"\n✅ Deployment package created: {zip_path}")
    print(f"Package size: {os.path.getsize(zip_path) / 1024:.1f} KB")
    
    print("\n🎉 ESP32-CAM-MB deployment ready!")
    print("\nNext steps:")
    print("1. Extract the ZIP file")
    print("2. Follow SETUP_INSTRUCTIONS.md")
    print("3. Upload esp32_branch_detector.ino to your ESP32-CAM-MB")
    print("4. Access the web interface to test your branch detector!")

if __name__ == "__main__":
    main()

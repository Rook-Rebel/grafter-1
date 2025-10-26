// ESP32-CAM-MB Branch Detection - Debug Version
// AI-Thinker ESP32-CAM Module with enhanced WiFi debugging

#include "esp_camera.h"
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoJson.h>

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

// WiFi credentials
const char* ssid = "iPhone";
const char* password = "12345678x";

// Web server
WebServer server(80);

// Detection results
struct Detection {
  float x, y, width, height;
  float confidence;
  int class_id;
  unsigned long timestamp;
};

Detection detections[2];
int detection_count = 0;
unsigned long last_detection_time = 0;

// Simple HTML page
const char* html_page = R"rawliteral(
<!DOCTYPE html>
<html>
<head>
    <title>Branch Detector - გადაჭერი აქ</title>
    <meta charset="UTF-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f0f0f0; }
        .container { max-width: 800px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; }
        h1 { color: #2c5530; text-align: center; }
        .camera-container { text-align: center; margin: 20px 0; }
        #camera-stream { max-width: 100%; height: auto; border: 2px solid #2c5530; }
        .status { text-align: center; padding: 10px; background: #d4edda; margin: 10px 0; }
        button { background: #2c5530; color: white; border: none; padding: 10px 20px; margin: 5px; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🌿 Branch Detector - გადაჭერი აქ</h1>
        <div class="camera-container">
            <img id="camera-stream" src="/stream" alt="Camera Stream">
        </div>
        <div class="status" id="status">Status: Loading...</div>
        <div style="text-align: center;">
            <button onclick="refreshStream()">Refresh Stream</button>
            <button onclick="getDetections()">Get Detections</button>
        </div>
    </div>
    <script>
        function refreshStream() {
            document.getElementById('camera-stream').src = '/stream?' + new Date().getTime();
        }
        function getDetections() {
            fetch('/detections').then(r => r.json()).then(d => {
                document.getElementById('status').innerHTML = 'Detections: ' + d.count;
            });
        }
        setInterval(getDetections, 2000);
        setInterval(refreshStream, 5000);
    </script>
</body>
</html>
)rawliteral";

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  Serial.println("\n==========================================");
  Serial.println("ESP32-CAM-MB Branch Detector Starting...");
  Serial.println("AI-Thinker ESP32-CAM Module");
  Serial.println("==========================================");
  
  // Initialize camera first
  Serial.println("Initializing camera...");
  if (!initCamera()) {
    Serial.println("❌ Camera initialization FAILED!");
    Serial.println("Check camera connections and try again.");
    return;
  }
  Serial.println("✅ Camera initialized successfully");
  
  // Connect to WiFi with detailed logging
  Serial.println("\nConnecting to WiFi...");
  Serial.println("SSID: " + String(ssid));
  Serial.println("Password: " + String(password));
  
  WiFi.begin(ssid, password);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 30) {
    delay(1000);
    Serial.print(".");
    attempts++;
    
    if (attempts % 10 == 0) {
      Serial.println();
      Serial.println("WiFi Status: " + String(WiFi.status()));
      Serial.println("Attempts: " + String(attempts) + "/30");
    }
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.println("✅ WiFi connected successfully!");
    Serial.println("IP address: " + WiFi.localIP().toString());
    Serial.println("Signal strength: " + String(WiFi.RSSI()) + " dBm");
    Serial.println("MAC address: " + WiFi.macAddress());
  } else {
    Serial.println();
    Serial.println("❌ WiFi connection FAILED!");
    Serial.println("WiFi Status: " + String(WiFi.status()));
    Serial.println("Possible issues:");
    Serial.println("- iPhone hotspot not enabled");
    Serial.println("- Wrong password");
    Serial.println("- Network not in range");
    Serial.println("- ESP32 WiFi module issue");
    return;
  }
  
  // Setup web server
  Serial.println("\nSetting up web server...");
  server.on("/", handleRoot);
  server.on("/stream", handleStream);
  server.on("/detections", handleDetections);
  server.on("/status", handleStatus);
  
  server.begin();
  Serial.println("✅ Web server started");
  Serial.println("\n==========================================");
  Serial.println("🌿 Branch Detector Ready!");
  Serial.println("Open your browser and go to:");
  Serial.println("http://" + WiFi.localIP().toString());
  Serial.println("==========================================");
}

void loop() {
  server.handleClient();
  
  // Run detection every 3 seconds
  if (millis() - last_detection_time > 3000) {
    runDetection();
    last_detection_time = millis();
  }
  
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
  
  // Frame size and quality
  config.frame_size = FRAMESIZE_VGA; // 640x480
  config.jpeg_quality = 12;
  config.fb_count = 2;
  
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("❌ Camera init failed with error 0x%x\n", err);
    return false;
  }
  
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
  // Simulate detection for testing
  detection_count = 0;
  
  if (random(100) < 30) { // 30% chance of detection
    detection_count = 1;
    detections[0].x = random(50, 300);
    detections[0].y = random(50, 300);
    detections[0].width = random(30, 120);
    detections[0].height = random(30, 120);
    detections[0].confidence = random(30, 90) / 100.0;
    detections[0].class_id = 1;
    detections[0].timestamp = millis();
    
    Serial.println("🌿 Branch detected! Confidence: " + String(detections[0].confidence));
  }
}

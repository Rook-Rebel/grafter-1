// ESP32-CAM-MB Simple Test - No WiFi Required
// Just test camera and basic functionality

#include "esp_camera.h"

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

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  Serial.println("\n==========================================");
  Serial.println("ESP32-CAM-MB Simple Test");
  Serial.println("==========================================");
  
  // Test camera
  Serial.println("Testing camera...");
  if (initCamera()) {
    Serial.println("✅ Camera OK!");
    
    // Take a test picture
    camera_fb_t * fb = esp_camera_fb_get();
    if (fb) {
      Serial.println("✅ Camera capture OK!");
      Serial.println("Image size: " + String(fb->len) + " bytes");
      esp_camera_fb_return(fb);
    } else {
      Serial.println("❌ Camera capture failed!");
    }
  } else {
    Serial.println("❌ Camera initialization failed!");
  }
  
  // Test WiFi
  Serial.println("\nTesting WiFi...");
  WiFi.begin("iPhone", "12345678x");
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(1000);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.println("✅ WiFi OK!");
    Serial.println("IP: " + WiFi.localIP().toString());
  } else {
    Serial.println();
    Serial.println("❌ WiFi failed!");
    Serial.println("Status: " + String(WiFi.status()));
  }
  
  Serial.println("\n==========================================");
  Serial.println("Test completed!");
  Serial.println("==========================================");
}

void loop() {
  delay(1000);
  Serial.println("ESP32-CAM-MB is running...");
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
  
  config.frame_size = FRAMESIZE_VGA;
  config.jpeg_quality = 12;
  config.fb_count = 2;
  
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x\n", err);
    return false;
  }
  
  return true;
}

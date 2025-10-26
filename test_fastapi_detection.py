#!/usr/bin/env python3
"""
Test script for FastAPI detection endpoint
"""

import requests
import cv2
import numpy as np
import os

def test_detection():
    """Test the detection endpoint with a real training image"""
    
    # Find a training image
    train_dir = "train/images"
    if not os.path.exists(train_dir):
        print("❌ Training directory not found")
        return
    
    # Get first image
    images = [f for f in os.listdir(train_dir) if f.endswith('.jpg')]
    if not images:
        print("❌ No training images found")
        return
    
    image_path = os.path.join(train_dir, images[0])
    print(f"🧪 Testing detection with: {image_path}")
    
    # Read image
    image = cv2.imread(image_path)
    if image is None:
        print("❌ Failed to read image")
        return
    
    # Encode as JPEG
    _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 80])
    
    # Send to backend
    try:
        files = {'file': ('test.jpg', buffer.tobytes(), 'image/jpeg')}
        response = requests.post('http://localhost:7860/detect', files=files)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Detection successful!")
            print(f"   Image size: {result['w']}x{result['h']}")
            print(f"   Inference time: {result['inference_time']*1000:.1f}ms")
            print(f"   Detections: {len(result['boxes'])}")
            
            for i, box in enumerate(result['boxes']):
                print(f"   Box {i+1}: ({box['x1']:.1f}, {box['y1']:.1f}) to ({box['x2']:.1f}, {box['y2']:.1f})")
                print(f"            Confidence: {box['confidence']:.3f}")
        else:
            print(f"❌ Detection failed: {response.status_code}")
            print(f"   Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Request failed: {e}")

if __name__ == "__main__":
    test_detection()

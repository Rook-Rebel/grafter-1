#!/usr/bin/env python3
"""
Test script for FastAPI annotation endpoint
"""

import requests
import cv2
import numpy as np
import os

def test_annotation():
    """Test the annotation endpoint with a real training image"""
    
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
    print(f"🧪 Testing annotation with: {image_path}")
    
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
        response = requests.post('http://localhost:7860/annotate', files=files)
        
        if response.status_code == 200:
            # Save annotated image
            annotated_path = 'annotated_test.jpg'
            with open(annotated_path, 'wb') as f:
                f.write(response.content)
            
            inference_time = float(response.headers.get('X-Inference-Time', 0)) * 1000
            
            print(f"✅ Annotation successful!")
            print(f"   Image size: {image.shape[1]}x{image.shape[0]}")
            print(f"   Inference time: {inference_time:.1f}ms")
            print(f"   Annotated image saved: {annotated_path}")
            print(f"   Content-Type: {response.headers.get('Content-Type')}")
        else:
            print(f"❌ Annotation failed: {response.status_code}")
            print(f"   Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Request failed: {e}")

if __name__ == "__main__":
    test_annotation()

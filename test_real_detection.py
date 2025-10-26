#!/usr/bin/env python3
"""
Test script to verify AI Vision detection with real training images
"""

import requests
import base64
import cv2
import numpy as np
import os

def test_with_real_image():
    """Test the detection endpoint with a real training image"""
    try:
        # Find a training image
        train_dir = 'train/images'
        if os.path.exists(train_dir):
            images = [f for f in os.listdir(train_dir) if f.endswith('.jpg')]
            if images:
                # Use the first training image
                img_path = os.path.join(train_dir, images[0])
                print(f"Testing with image: {img_path}")
                
                # Load the image
                img = cv2.imread(img_path)
                if img is not None:
                    # Resize to 640x480
                    img = cv2.resize(img, (640, 480))
                    
                    # Encode as base64
                    _, buffer = cv2.imencode('.jpg', img)
                    img_base64 = base64.b64encode(buffer).decode('utf-8')
                    
                    # Send to detection endpoint
                    response = requests.post('http://localhost:5000/api/detect', 
                                           json={'image': f'data:image/jpeg;base64,{img_base64}'})
                    
                    if response.status_code == 200:
                        result = response.json()
                        print(f"✅ Detection successful! Found {len(result.get('detections', []))} branches")
                        for i, detection in enumerate(result.get('detections', [])):
                            bbox = detection['bbox']
                            conf = detection['confidence']
                            print(f"  Detection {i+1}: confidence {conf:.2f}")
                            print(f"    Bbox: ({bbox['x1']:.1f}, {bbox['y1']:.1f}) to ({bbox['x2']:.1f}, {bbox['y2']:.1f})")
                        
                        if result.get('debug'):
                            print(f"Debug info: {result['debug']}")
                    else:
                        print(f"❌ Detection failed: {response.status_code}")
                        print(response.text)
                else:
                    print("❌ Could not load training image")
            else:
                print("❌ No training images found")
        else:
            print("❌ Training directory not found")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == '__main__':
    print("🧪 Testing AI Vision Detection with Real Training Image...")
    test_with_real_image()

#!/usr/bin/env python3
"""
Test script to verify AI Vision detection is working
"""

import requests
import base64
import cv2
import numpy as np
import json

def create_test_image():
    """Create a test image with branch-like shapes"""
    # Create a 640x480 image
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Draw branch-like shapes with more realistic colors and shapes
    # Main trunk (brown)
    cv2.rectangle(img, (250, 200), (350, 220), (101, 67, 33), -1)  # Dark brown trunk
    
    # Branches (green)
    cv2.rectangle(img, (200, 150), (300, 170), (34, 139, 34), -1)   # Forest green branch 1
    cv2.rectangle(img, (300, 150), (400, 170), (34, 139, 34), -1)  # Forest green branch 2
    
    # Small branches
    cv2.rectangle(img, (220, 120), (240, 140), (101, 67, 33), -1)   # Small brown branch
    cv2.rectangle(img, (360, 120), (380, 140), (101, 67, 33), -1)  # Small brown branch
    
    # Add some texture with lines
    cv2.line(img, (250, 200), (250, 220), (139, 69, 19), 2)  # Trunk line
    cv2.line(img, (300, 150), (300, 170), (139, 69, 19), 2)  # Branch line
    
    return img

def test_detection():
    """Test the detection endpoint"""
    try:
        # Create test image
        test_img = create_test_image()
        
        # Encode as base64
        _, buffer = cv2.imencode('.jpg', test_img)
        img_base64 = base64.b64encode(buffer).decode('utf-8')
        
        # Send to detection endpoint
        response = requests.post('http://localhost:5000/api/detect', 
                               json={'image': f'data:image/jpeg;base64,{img_base64}'})
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Detection successful!")
            print(f"Detections found: {len(result.get('detections', []))}")
            
            for i, detection in enumerate(result.get('detections', [])):
                bbox = detection['bbox']
                conf = detection['confidence']
                class_name = detection.get('class', 'unknown')
                print(f"  Detection {i+1}: {class_name} (confidence: {conf:.2f})")
                print(f"    Bbox: ({bbox['x1']:.1f}, {bbox['y1']:.1f}) to ({bbox['x2']:.1f}, {bbox['y2']:.1f})")
            
            if result.get('debug'):
                print(f"Debug info: {result['debug']}")
                
        else:
            print(f"❌ Detection failed: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == '__main__':
    print("🧪 Testing AI Vision Detection...")
    test_detection()

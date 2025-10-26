#!/usr/bin/env python3
"""
Simple test to verify the annotation endpoint works
"""

import requests
import cv2
import numpy as np
import os

def test_simple_annotation():
    """Test with a simple synthetic image"""
    
    # Create a simple test image
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    test_image[100:200, 200:400] = [0, 255, 0]  # Green rectangle
    
    # Encode as JPEG
    _, buffer = cv2.imencode('.jpg', test_image, [cv2.IMWRITE_JPEG_QUALITY, 80])
    
    try:
        files = {'file': ('test.jpg', buffer.tobytes(), 'image/jpeg')}
        response = requests.post('http://localhost:7860/annotate', files=files)
        
        if response.status_code == 200:
            print("✅ Annotation endpoint working!")
            print(f"   Response size: {len(response.content)} bytes")
            print(f"   Content-Type: {response.headers.get('Content-Type')}")
            
            # Save result
            with open('test_annotation_result.jpg', 'wb') as f:
                f.write(response.content)
            print("   Result saved as: test_annotation_result.jpg")
        else:
            print(f"❌ Annotation failed: {response.status_code}")
            print(f"   Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Request failed: {e}")

if __name__ == "__main__":
    test_simple_annotation()

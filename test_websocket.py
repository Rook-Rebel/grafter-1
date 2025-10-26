#!/usr/bin/env python3
"""
Test WebSocket functionality for low-latency AI Vision
"""

import socketio
import base64
import cv2
import numpy as np
import time
import os

def test_websocket_detection():
    """Test WebSocket detection with real training image"""
    try:
        # Connect to WebSocket server
        sio = socketio.Client()
        
        @sio.event
        def connect():
            print("✅ WebSocket connected")
        
        @sio.event
        def disconnect():
            print("❌ WebSocket disconnected")
        
        @sio.event
        def detection_result(data):
            print(f"📡 Received detection result:")
            print(f"  Sequence: {data.get('seq', 'N/A')}")
            print(f"  Inference time: {data.get('inference_time', 0):.3f}s")
            print(f"  Detections: {len(data.get('detections', []))}")
            
            for i, det in enumerate(data.get('detections', [])):
                bbox = det['bbox']
                conf = det['confidence']
                print(f"    Detection {i+1}: confidence {conf:.2f}")
                print(f"      Bbox: ({bbox['x1']:.1f}, {bbox['y1']:.1f}) to ({bbox['x2']:.1f}, {bbox['y2']:.1f})")
        
        # Connect to server
        sio.connect('http://localhost:5000')
        
        # Find a training image
        train_dir = 'train/images'
        if os.path.exists(train_dir):
            images = [f for f in os.listdir(train_dir) if f.endswith('.jpg')]
            if images:
                img_path = os.path.join(train_dir, images[0])
                print(f"Testing WebSocket detection with: {img_path}")
                
                # Load and prepare image
                img = cv2.imread(img_path)
                if img is not None:
                    # Resize to 640x480
                    img = cv2.resize(img, (640, 480))
                    
                    # Encode as JPEG
                    _, buffer = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 60])
                    img_bytes = buffer.tobytes()
                    
                    print(f"Sending frame: {len(img_bytes)} bytes")
                    
                    # Send frame via WebSocket
                    start_time = time.time()
                    sio.emit('detect_frame', {
                        'frame': img_bytes,
                        'seq': 1
                    })
                    
                    # Wait for response
                    time.sleep(2)
                    
                    total_time = time.time() - start_time
                    print(f"Total round-trip time: {total_time:.3f}s")
                    
                else:
                    print("❌ Could not load training image")
            else:
                print("❌ No training images found")
        else:
            print("❌ Training directory not found")
        
        # Disconnect
        sio.disconnect()
        
    except Exception as e:
        print(f"❌ WebSocket test failed: {e}")

if __name__ == '__main__':
    print("🧪 Testing WebSocket Low-Latency Detection...")
    test_websocket_detection()

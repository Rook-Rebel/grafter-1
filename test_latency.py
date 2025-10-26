#!/usr/bin/env python3
"""
Comprehensive latency test for AI Vision optimization
"""

import socketio
import base64
import cv2
import numpy as np
import time
import os
import statistics

def test_latency_performance():
    """Test end-to-end latency performance"""
    try:
        # Connect to WebSocket server
        sio = socketio.Client()
        
        latencies = []
        inference_times = []
        
        @sio.event
        def connect():
            print("✅ WebSocket connected")
        
        @sio.event
        def disconnect():
            print("❌ WebSocket disconnected")
        
        @sio.event
        def detection_result(data):
            end_time = time.time()
            latency = (end_time - start_time) * 1000  # Convert to ms
            inference_time = data.get('inference_time', 0) * 1000
            
            latencies.append(latency)
            inference_times.append(inference_time)
            
            print(f"📡 Latency: {latency:.1f}ms (inference: {inference_time:.1f}ms)")
        
        # Connect to server
        sio.connect('http://localhost:5000')
        
        # Find a training image
        train_dir = 'train/images'
        if os.path.exists(train_dir):
            images = [f for f in os.listdir(train_dir) if f.endswith('.jpg')]
            if images:
                img_path = os.path.join(train_dir, images[0])
                print(f"Testing latency with: {img_path}")
                
                # Load and prepare image
                img = cv2.imread(img_path)
                if img is not None:
                    # Resize to 640x480 for consistency
                    img = cv2.resize(img, (640, 480))
                    
                    # Encode as JPEG
                    _, buffer = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 60])
                    img_bytes = buffer.tobytes()
                    
                    print(f"Sending {len(img_bytes)} bytes...")
                    
                    # Send multiple frames to get average latency
                    for i in range(10):
                        start_time = time.time()
                        sio.emit('detect_frame', {
                            'frame': img_bytes,
                            'seq': i + 1
                        })
                        
                        # Wait for response
                        time.sleep(0.1)
                    
                    # Wait for all responses
                    time.sleep(2)
                    
                    # Calculate statistics
                    if latencies:
                        avg_latency = statistics.mean(latencies)
                        min_latency = min(latencies)
                        max_latency = max(latencies)
                        avg_inference = statistics.mean(inference_times)
                        
                        print(f"\n📊 PERFORMANCE RESULTS:")
                        print(f"  Average Latency: {avg_latency:.1f}ms")
                        print(f"  Min Latency: {min_latency:.1f}ms")
                        print(f"  Max Latency: {max_latency:.1f}ms")
                        print(f"  Average Inference: {avg_inference:.1f}ms")
                        
                        if avg_latency < 150:
                            print(f"  ✅ TARGET MET: <150ms latency achieved!")
                        else:
                            print(f"  ⚠️  TARGET MISSED: {avg_latency:.1f}ms > 150ms")
                    
                else:
                    print("❌ Could not load training image")
            else:
                print("❌ No training images found")
        else:
            print("❌ Training directory not found")
        
        # Disconnect
        sio.disconnect()
        
    except Exception as e:
        print(f"❌ Latency test failed: {e}")

if __name__ == '__main__':
    print("⚡ Testing AI Vision Latency Performance...")
    test_latency_performance()

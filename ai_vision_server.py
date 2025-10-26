#!/usr/bin/env python3
"""
AI Vision Backend Server for Smart Grafting App
Handles YOLOv8 model inference for real-time branch detection
"""

import os
import io
import base64
import json
import time
import asyncio
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import cv2
import numpy as np
from ultralytics import YOLO
from PIL import Image
import logging
import torch

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend requests
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Global model variable
model = None
model_loaded = False
device = None
warmup_done = False

def load_model():
    """Load the trained YOLOv8 model with GPU acceleration"""
    global model, model_loaded, device, warmup_done
    try:
        model_path = "runs/detect/train3/weights/best.pt"
        if not os.path.exists(model_path):
            logger.error(f"Model file not found: {model_path}")
            return False
        
        logger.info(f"Loading YOLOv8 model from: {model_path}")
        model = YOLO(model_path)
        
        # GPU acceleration setup
        if torch.cuda.is_available():
            device = "cuda"
            model.to(device)
            torch.backends.cudnn.benchmark = True
            logger.info(f"✅ GPU acceleration enabled: {torch.cuda.get_device_name()}")
        else:
            device = "cpu"
            logger.info("⚠️ GPU not available, using CPU")
        
        # Warmup with dummy data
        if device == "cuda":
            logger.info("🔥 Warming up GPU...")
            dummy_image = np.zeros((480, 640, 3), dtype=np.uint8)
            _ = model.predict(dummy_image, imgsz=512, conf=0.5, device=device, half=True, verbose=False)
            warmup_done = True
            logger.info("✅ GPU warmup completed")
        
        model_loaded = True
        logger.info("✅ Model loaded successfully!")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to load model: {e}")
        return False

def preprocess_image(image_data):
    """Convert base64 image to OpenCV format"""
    try:
        # Remove data URL prefix if present
        if ',' in image_data:
            image_data = image_data.split(',')[1]
        
        # Decode base64
        image_bytes = base64.b64decode(image_data)
        
        # Convert to PIL Image
        pil_image = Image.open(io.BytesIO(image_bytes))
        
        # Convert to OpenCV format (BGR)
        cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        
        return cv_image
    except Exception as e:
        logger.error(f"Error preprocessing image: {e}")
        return None

def postprocess_detections(results, max_detections=2, min_confidence=0.3):
    """Process YOLOv8 results and return top detections by area"""
    detections = []
    
    try:
        # YOLOv8 returns a list of results, get the first one
        result = results[0] if results else None
        if result is None:
            return detections
            
        boxes = result.boxes
        if boxes is not None and len(boxes) > 0:
            # Get all detections above threshold
            confidences = boxes.conf.cpu().numpy()
            valid_indices = np.where(confidences >= min_confidence)[0]
            
            if len(valid_indices) > 0:
                # Calculate areas and sort by area (largest first)
                areas = []
                for idx in valid_indices:
                    xyxy = boxes.xyxy[idx].cpu().numpy()
                    x1, y1, x2, y2 = xyxy
                    area = (x2 - x1) * (y2 - y1)
                    areas.append((area, idx))
                
                # Sort by area (largest first) and take top N
                areas.sort(reverse=True)
                top_indices = [idx for _, idx in areas[:max_detections]]
                
                for i, idx in enumerate(top_indices):
                    xyxy = boxes.xyxy[idx].cpu().numpy()
                    x1, y1, x2, y2 = xyxy
                    conf = float(confidences[idx])
                    class_id = int(boxes.cls[idx].cpu().numpy())
                    class_name = model.names.get(class_id, 'unknown')
                    
                    detection = {
                        'id': i,
                        'bbox': {
                            'x1': float(x1),
                            'y1': float(y1),
                            'x2': float(x2),
                            'y2': float(y2)
                        },
                        'confidence': conf,
                        'label': 'გადაჭერი აქ',  # Georgian text
                        'class': class_name,
                        'class_id': class_id,
                        'area': float((x2 - x1) * (y2 - y1))
                    }
                    detections.append(detection)
        
        return detections
    except Exception as e:
        logger.error(f"Error postprocessing detections: {e}")
        return []

def preprocess_blob(image_blob):
    """Convert binary blob to OpenCV format"""
    try:
        # Convert bytes to numpy array
        nparr = np.frombuffer(image_blob, np.uint8)
        # Decode JPEG
        cv_image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        return cv_image
    except Exception as e:
        logger.error(f"Error preprocessing blob: {e}")
        return None

@app.route('/')
def index():
    """Serve the main HTML file"""
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('.', filename)

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'model_loaded': model_loaded,
        'timestamp': time.time()
    })

@socketio.on('connect')
def handle_connect():
    """Handle WebSocket connection"""
    logger.info(f"Client connected: {request.sid}")
    emit('status', {'message': 'Connected to AI Vision server'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle WebSocket disconnection"""
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('detect_frame')
def handle_detect_frame(data):
    """Handle real-time frame detection via WebSocket"""
    try:
        if not model_loaded:
            emit('detection_result', {
                'error': 'Model not loaded',
                'detections': [],
                'seq': data.get('seq', 0)
            })
            return
        
        # Get frame data and sequence number
        frame_data = data.get('frame')
        seq = data.get('seq', 0)
        
        if not frame_data:
            emit('detection_result', {
                'error': 'No frame data',
                'detections': [],
                'seq': seq
            })
            return
        
        # Preprocess blob data
        cv_image = preprocess_blob(frame_data)
        if cv_image is None:
            emit('detection_result', {
                'error': 'Invalid frame data',
                'detections': [],
                'seq': seq
            })
            return
        
        # Run optimized inference
        start_time = time.time()
        if device == "cuda" and warmup_done:
            # GPU inference with FP16 and optimized settings
            results = model.predict(cv_image, imgsz=320, conf=0.25, device=device, half=True, verbose=False, max_det=2)
        else:
            # CPU inference with optimized settings
            results = model.predict(cv_image, imgsz=320, conf=0.25, verbose=False, max_det=2)
        
        inference_time = time.time() - start_time
        
        # Postprocess results - get top 2 detections by area
        detections = postprocess_detections(results, max_detections=2, min_confidence=0.3)
        
        # Send result back via WebSocket
        emit('detection_result', {
            'detections': detections,
            'inference_time': inference_time,
            'seq': seq,
            'timestamp': time.time()
        })
        
    except Exception as e:
        logger.error(f"WebSocket detection error: {e}")
        emit('detection_result', {
            'error': str(e),
            'detections': [],
            'seq': data.get('seq', 0)
        })

@app.route('/api/detect', methods=['POST'])
def detect_branches():
    """Legacy HTTP detection endpoint for compatibility"""
    try:
        if not model_loaded:
            return jsonify({
                'error': 'Model not loaded',
                'detections': []
            }), 500
        
        # Get image data from request
        data = request.get_json()
        if not data or ('image' not in data and 'frame' not in data):
            return jsonify({
                'error': 'No image data provided',
                'detections': []
            }), 400
        
        # Use 'frame' if available, otherwise 'image'
        image_data = data.get('frame') or data.get('image')
        
        # Preprocess image
        cv_image = preprocess_image(image_data)
        if cv_image is None:
            return jsonify({
                'error': 'Invalid image data',
                'detections': []
            }), 400
        
        # Run optimized inference
        start_time = time.time()
        if device == "cuda" and warmup_done:
            # GPU inference with FP16 and optimized settings
            results = model.predict(cv_image, imgsz=320, conf=0.25, device=device, half=True, verbose=False, max_det=2)
        else:
            # CPU inference with optimized settings
            results = model.predict(cv_image, imgsz=320, conf=0.25, verbose=False, max_det=2)
        inference_time = time.time() - start_time
        
        # Postprocess results
        detections = postprocess_detections(results, max_detections=2, min_confidence=0.3)
        
        return jsonify({
            'detections': detections,
            'inference_time': inference_time,
            'timestamp': time.time()
        })
        
    except Exception as e:
        logger.error(f"Detection error: {e}")
        return jsonify({
            'error': str(e),
            'detections': []
        }), 500

@app.route('/api/test-model', methods=['GET'])
def test_model():
    """Test endpoint to verify model is working"""
    try:
        if not model_loaded:
            return jsonify({'error': 'Model not loaded'}), 500
        
        # Create a test image with a branch-like shape
        test_image = np.zeros((480, 640, 3), dtype=np.uint8)
        # Draw a simple branch-like shape
        cv2.rectangle(test_image, (200, 100), (400, 120), (139, 69, 19), -1)  # Brown trunk
        cv2.rectangle(test_image, (250, 80), (350, 100), (0, 100, 0), -1)    # Green leaves
        cv2.rectangle(test_image, (300, 60), (320, 80), (139, 69, 19), -1)  # Small branch
        
        # Run inference on test image
        results = model.predict(test_image, imgsz=640, conf=0.1, verbose=False)
        
        # Check if model produces any output
        has_results = len(results) > 0
        has_boxes = has_results and hasattr(results[0], 'boxes') and results[0].boxes is not None
        
        return jsonify({
            'model_loaded': model_loaded,
            'test_image_shape': test_image.shape,
            'has_results': has_results,
            'has_boxes': has_boxes,
            'results_count': len(results) if results else 0,
            'model_classes': model.names if hasattr(model, 'names') else None
        })
        
    except Exception as e:
        logger.error(f"Model test error: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Load model on startup
    logger.info("🚀 Starting AI Vision Server...")
    
    if load_model():
        logger.info("✅ Server ready! Model loaded successfully.")
        socketio.run(app, host='0.0.0.0', port=5000, debug=True)
    else:
        logger.error("❌ Failed to load model. Server not started.")

#!/usr/bin/env python3
"""
FastAPI Backend Server for Smart Grafting AI Vision
Uses the SAME YOLOv8 weights as terminal for consistent detection
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from ultralytics import YOLO
import uvicorn
import torch
import cv2
import numpy as np
import time
import logging
from typing import List, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_georgian_labels(frame, boxes):
    """Model-level visualization: Draw bright green frames with Georgian text directly in YOLO pipeline"""
    annotated_frame = frame.copy()
    
    # Limit to top 2 detections for clarity and performance
    if len(boxes) > 2:
        boxes = boxes[:2]
    
    for i, box in enumerate(boxes):
        # Get bounding box coordinates
        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
        conf = box.conf[0].cpu().numpy()
        
        # Only draw if confidence >= 0.5 for professional accuracy
        if conf < 0.5:
            continue
            
        # MODEL VISUALIZATION: Draw bright green bounding box (#00FF66) with 3px thickness
        # BGR color: (102, 255, 0) for #00FF66
        cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (102, 255, 0), 3)  # Bright green #00FF66, 3px thick
        
        # Calculate center for text positioning
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2
        box_width = x2 - x1
        
        # MODEL VISUALIZATION: Draw Georgian text "გადაჭერი აქ" directly in model pipeline
        text = "გადაჭერი აქ"
        
        # Font settings: cv2.FONT_HERSHEY_SIMPLEX, bold, same green (#00FF66)
        font_scale = max(0.7, min(1.0, box_width / 150))  # Scale between 0.7-1.0 based on box size
        thickness = 2  # Bold text
        
        # Get text size for proper centering
        (text_width, text_height), baseline = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)
        
        # Position text directly above the bounding box
        text_x = center_x - text_width // 2
        text_y = y1 - 15  # 15px above the box
        
        # MODEL VISUALIZATION: Draw thin black outline for text readability
        cv2.putText(annotated_frame, text, (text_x - 1, text_y - 1), 
                   cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), thickness + 1)  # Black outline
        cv2.putText(annotated_frame, text, (text_x + 1, text_y + 1), 
                   cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), thickness + 1)  # Black outline
        cv2.putText(annotated_frame, text, (text_x - 1, text_y + 1), 
                   cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), thickness + 1)  # Black outline
        cv2.putText(annotated_frame, text, (text_x + 1, text_y - 1), 
                   cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), thickness + 1)  # Black outline
        
        # MODEL VISUALIZATION: Draw main text in bright green (#00FF66)
        cv2.putText(annotated_frame, text, (text_x, text_y), 
                   cv2.FONT_HERSHEY_SIMPLEX, font_scale, (102, 255, 0), thickness)
        
        # MODEL VISUALIZATION: Draw center cut line for precise grafting guidance
        cv2.line(annotated_frame, (x1, center_y), (x2, center_y), (102, 255, 0), 2)
    
    return annotated_frame

app = FastAPI(title="Smart Grafting AI Vision", version="1.0.0")

# Enable CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins including file:// and localhost:*
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global model configuration - SAME PATH as terminal
MODEL_PATH = "runs/detect/train3/weights/best.pt"
model = None
device = None
HALF = False
model_loaded = False

def load_model():
    """Load the trained YOLOv8 model with GPU acceleration"""
    global model, device, HALF, model_loaded
    
    try:
        logger.info(f"🚀 Loading YOLOv8 model from: {MODEL_PATH}")
        
        if not os.path.exists(MODEL_PATH):
            logger.error(f"❌ Model file not found: {MODEL_PATH}")
            return False
        
        # Load model
        model = YOLO(MODEL_PATH)
        
        # Setup device
        if torch.cuda.is_available():
            device = "cuda:0"
            model.to(device)
            HALF = True
            logger.info(f"✅ GPU acceleration enabled: {torch.cuda.get_device_name()}")
        else:
            device = "cpu"
            HALF = False
            logger.info("⚠️ GPU not available, using CPU")
        
        # Warmup for speed
        logger.info("🔥 Warming up model...")
        dummy_image = np.zeros((480, 640, 3), dtype=np.uint8)
        _ = model.predict(dummy_image, imgsz=512, conf=0.5, device=device, half=HALF, verbose=False)
        logger.info("✅ Model warmup completed")
        
        model_loaded = True
        logger.info("✅ Model loaded successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to load model: {e}")
        return False

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "ok": model_loaded,
        "device": device,
        "model": MODEL_PATH,
        "half_precision": HALF,
        "timestamp": time.time()
    }

@app.post("/annotate")
async def annotate_frame(file: UploadFile = File(...)):
    """Annotate frame with YOLOv8 detection - EXACTLY like Ultralytics live stream"""
    try:
        if not model_loaded:
            raise HTTPException(status_code=500, detail="Model not loaded")
        
        # Read image bytes
        data = await file.read()
        arr = np.frombuffer(data, np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        
        if frame is None:
            raise HTTPException(status_code=400, detail="Invalid image data")
        
        H, W = frame.shape[:2]
        
        # Run inference - OPTIMIZED for better accuracy
        start_time = time.time()
        results = model.predict(
            frame, 
            imgsz=960,  # Same as terminal: --imgsz 960
            conf=0.55,  # Higher confidence for better accuracy (0.5-0.6 range)
            iou=0.45,
            device=device,
            half=HALF, 
            verbose=False,
            stream=False
        )
        inference_time = time.time() - start_time
        
        # Get annotated image with custom Georgian labels
        annotated_frame = results[0].plot(labels=False, conf=False)  # Disable default labels
        
        # Add custom Georgian labels and styling
        if len(results[0].boxes) > 0:
            annotated_frame = add_georgian_labels(annotated_frame, results[0].boxes)
        
        # Encode to JPEG
        success, buffer = cv2.imencode(".jpg", annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to encode image")
        
        logger.info(f"Annotated frame: {W}x{H}, inference: {inference_time*1000:.1f}ms")
        
        # Return annotated JPEG
        return Response(
            content=buffer.tobytes(),
            media_type="image/jpeg",
            headers={"X-Inference-Time": str(inference_time)}
        )
        
    except Exception as e:
        logger.error(f"Annotation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/detect")
async def detect_branches(file: UploadFile = File(...)):
    """Legacy detection endpoint for compatibility"""
    try:
        if not model_loaded:
            raise HTTPException(status_code=500, detail="Model not loaded")
        
        # Read image bytes
        data = await file.read()
        arr = np.frombuffer(data, np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        
        if frame is None:
            raise HTTPException(status_code=400, detail="Invalid image data")
        
        H, W = frame.shape[:2]
        logger.info(f"Processing image: {W}x{H}")
        
        # Run inference - EXACT SAME PARAMETERS as terminal
        start_time = time.time()
        res = model.predict(
            frame, 
            imgsz=960,  # Same as terminal: --imgsz 960
            conf=0.25,  # Same as terminal: --conf 0.25
            iou=0.45,
            device=device,
            half=HALF, 
            verbose=False,
            stream=False
        )[0]
        inference_time = time.time() - start_time
        
        # Process results
        boxes = []
        if res.boxes is not None and len(res.boxes) > 0:
            xyxy = res.boxes.xyxy.cpu().numpy()
            confs = res.boxes.conf.cpu().numpy()
            
            # Keep top 1-2 largest by area
            areas = (xyxy[:, 2] - xyxy[:, 0]) * (xyxy[:, 3] - xyxy[:, 1])
            order = np.argsort(-areas)[:2]  # Top 2 largest
            
            for i in order:
                x1, y1, x2, y2 = xyxy[i].tolist()
                conf = confs[i]
                
                # Clamp coordinates to image bounds
                x1 = max(0, min(W, x1))
                x2 = max(0, min(W, x2))
                y1 = max(0, min(H, y1))
                y2 = max(0, min(H, y2))
                
                boxes.append({
                    "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                    "confidence": float(conf),
                    "area": float((x2-x1) * (y2-y1))
                })
        
        logger.info(f"Found {len(boxes)} detections in {inference_time*1000:.1f}ms")
        
        return {
            "boxes": boxes,
            "w": W,
            "h": H,
            "inference_time": inference_time,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Detection error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Smart Grafting AI Vision Server",
        "version": "1.0.0",
        "model_path": MODEL_PATH,
        "status": "running"
    }

if __name__ == "__main__":
    import os
    
    # Load model on startup
    if load_model():
        logger.info("🚀 Starting FastAPI server on http://localhost:7860")
        uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
    else:
        logger.error("❌ Failed to load model. Server not started.")
        exit(1)
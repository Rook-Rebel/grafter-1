# 🌿 ჭკვიანი სამყნობი მოწყობილობა - Smart Grafting Device

A single-page web application with dark glassmorphism UI for hazelnut grafting guidance using AI vision.

## 🚀 Quick Start

### Option 1: Python Server (Recommended)
```bash
python server.py
```
This will start a local server at `http://localhost:8000` and automatically open your browser.

### Option 2: Direct File Access
Simply open `index.html` in your web browser.

## 📁 Project Structure

```
Branch.v1i.yolov8/
├── index.html          # Main HTML page
├── styles.css          # Dark glassmorphism CSS
├── app.js             # JavaScript app with ONNX inference
├── server.py          # Local development server
├── labels.json        # Class labels
└── models/
    ├── best.onnx      # Your trained YOLOv8 model (ONNX format)
    └── labels.json    # Class labels (copy)
```

## 🎯 Features

### Home Screen
- **Header**: "ჭკვიანი სამყნობი მოწყობილობა" (Smart Grafting Device)
- **2×2 Method Tiles**:
  1. თხილის ირიბი ჭრა (Hazelnut Angled Splice)
  2. თხილის ფლატი (Hazelnut Splice)
  3. თხილის გვერდითი დამყნობა (Hazelnut Side Graft)
  4. თხილის ტოტზე დამყნობა (Hazelnut Branch)
- **AI VISION Card**: Click to open camera viewer

### AI VISION Viewer
- **Live Camera**: Browser camera access with real-time detection
- **ONNX Model**: Your trained YOLOv8 model running in browser
- **Detection Features**:
  - Max 2 bounding boxes (largest detections)
  - EMA smoothing to reduce jitter
  - Green horizontal "cut" line through box center
  - Georgian text "გადაჭერი აქ" in rounded translucent tags
  - Labels persist 3-4 seconds, then smooth fade-out
- **Controls**:
  - Start/Stop camera
  - Resolution selection (640×480, 480×360, 320×240)
  - FPS control (10/15/20 FPS)
  - Snapshot export (PNG with overlay)

## 🛠️ Technical Details

### AI Model
- **Format**: ONNX (converted from your PyTorch model)
- **Input**: 320×320 RGB images
- **Classes**: 3 classes (0, Branch, stem)
- **Runtime**: ONNX Runtime Web with WebGPU/WebGL/WASM fallback

### Browser Requirements
- **Modern browser** with WebRTC support (Chrome, Firefox, Safari, Edge)
- **Camera access** permission
- **WebGL/WebGPU** support for AI inference

### Performance
- **Target FPS**: 10-20 FPS depending on device
- **Detection smoothing**: EMA with α=0.3
- **Memory efficient**: Optimized tensor operations

## 🎨 Design

### Glassmorphism UI
- **Dark theme** with subtle gradients
- **Translucent elements** with backdrop blur
- **Rounded corners** and soft shadows
- **Smooth animations** and hover effects
- **Mobile responsive** design

### Typography
- **Georgian text**: Noto Sans Georgian font
- **English text**: Poppins font
- **Consistent hierarchy** and spacing

## 🔧 Development

### Hash Routing
- `#/home` - Home screen (default)
- `#/vision` - AI Vision camera viewer

### Model Loading
The app automatically loads:
1. ONNX model from `/models/best.onnx`
2. Class labels from `/models/labels.json`
3. ONNX Runtime Web from CDN

### Customization
- **Detection threshold**: Modify `confidence > 0.2` in `app.js`
- **Max detections**: Change `slice(0, 2)` in `applyNMS()`
- **Label persistence**: Adjust `labelHoldTime` and `labelFadeTime`
- **Smoothing**: Modify `alpha` value in `applySmoothing()`

## 📱 Mobile Support

The website is fully responsive and works on:
- **Desktop browsers** (Chrome, Firefox, Safari, Edge)
- **Mobile browsers** (iOS Safari, Chrome Mobile)
- **Tablet devices** with camera access

## 🚨 Troubleshooting

### Camera Issues
- **Permission denied**: Allow camera access in browser settings
- **No video**: Check camera is not used by another application
- **Poor performance**: Try lower resolution or FPS settings

### Model Issues
- **Loading failed**: Ensure `models/best.onnx` exists
- **Inference errors**: Check browser console for WebGL/WebGPU errors
- **Slow detection**: Try WebGL instead of WebGPU

### Performance Issues
- **Low FPS**: Reduce resolution or FPS settings
- **Memory usage**: Close other browser tabs
- **Detection lag**: Check if model is properly loaded

## 🌟 Future Enhancements

- **Method details**: Add instructions for each grafting method
- **Detection logging**: Save detection history
- **Export features**: Video recording with overlays
- **Multi-language**: Support for other languages
- **Offline mode**: Service worker for offline functionality

## 📄 License

This project is part of your YOLOv8 branch detection system.

---

**Ready to test?** Run `python server.py` and open your browser! 🚀

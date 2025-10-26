import argparse
import os
import time
from typing import Optional, Tuple

import cv2
import numpy as np
from ultralytics import YOLO

try:
    import torch
except Exception:  # pragma: no cover
    torch = None

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = None
    ImageDraw = None
    ImageFont = None


def find_georgian_font() -> Optional[str]:
    candidates = [
        os.path.join(os.environ.get("WINDIR", r"C:\\Windows"), "Fonts", "sylfaen.ttf"),
        os.path.join(os.environ.get("WINDIR", r"C:\\Windows"), "Fonts", "arial.ttf"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def draw_text_georgian(bgr_image: np.ndarray, text: str, font_size: int = 36) -> np.ndarray:
    if Image is None or ImageFont is None:
        return bgr_image
    font_path = find_georgian_font()
    if font_path is None:
        return bgr_image

    pil_img = Image.fromarray(cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_img)
    try:
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        return bgr_image

    # Position bottom-center margin (general helper)
    w, h = pil_img.size
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (w - text_w) // 2
    y = h - text_h - 20
    # Bright green #00FF7F with black outline
    draw.text((x, y), text, font=font, fill=(0, 255, 127), stroke_width=3, stroke_fill=(0, 0, 0))
    return cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGB2BGR)


def overlay_georgian_over_boxes(bgr_image: np.ndarray, results, text: str = "გადაჭერი აქ", font_size: int = 28) -> np.ndarray:
    if Image is None or ImageFont is None:
        return bgr_image
    font_path = find_georgian_font()
    if font_path is None:
        return bgr_image

    pil_img = Image.fromarray(cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_img)
    try:
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        return bgr_image

    # Iterate boxes from first result
    if not results:
        return bgr_image
    res0 = results[0]
    if getattr(res0, "boxes", None) is None or res0.boxes is None:
        return bgr_image

    xyxy = res0.boxes.xyxy.cpu().numpy().astype(int)
    for x1, y1, x2, y2 in xyxy:
        # Text centered at top of box with small margin
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = int((x1 + x2) / 2 - tw / 2)
        ty = max(0, y1 - th - 6)
        draw.text((tx, ty), text, font=font, fill=(0, 255, 127), stroke_width=3, stroke_fill=(0, 0, 0))

    return cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGB2BGR)


def overlay_georgian_specific_boxes(bgr_image: np.ndarray, boxes_xyxy: np.ndarray, text: str = "გადაჭერი აქ", font_size: int = 28) -> np.ndarray:
    if Image is None or ImageFont is None or boxes_xyxy is None or len(boxes_xyxy) == 0:
        return bgr_image
    font_path = find_georgian_font()
    if font_path is None:
        return bgr_image

    pil_img = Image.fromarray(cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_img)
    try:
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        return bgr_image

    for x1, y1, x2, y2 in boxes_xyxy.astype(int):
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = int((x1 + x2) / 2 - tw / 2)
        ty = max(0, int(y1) - th - 6)
        draw.text((tx, ty), text, font=font, fill=(0, 255, 127), stroke_width=3, stroke_fill=(0, 0, 0))

    return cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGB2BGR)


def iou_xyxy(a: np.ndarray, b: np.ndarray) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    inter_x1, inter_y1 = max(ax1, bx1), max(ay1, by1)
    inter_x2, inter_y2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, inter_x2 - inter_x1), max(0, inter_y2 - inter_y1)
    inter = iw * ih
    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    union = area_a + area_b - inter + 1e-6
    return inter / union


def select_topk_by_area(xyxy: np.ndarray, k: int) -> np.ndarray:
    if xyxy is None or len(xyxy) == 0:
        return xyxy
    areas = (np.clip(xyxy[:, 2] - xyxy[:, 0], 0, None) * np.clip(xyxy[:, 3] - xyxy[:, 1], 0, None))
    order = np.argsort(-areas)
    return xyxy[order[:k]]


def smooth_boxes(prev: np.ndarray, curr: np.ndarray, beta: float = 0.7, iou_thresh: float = 0.1) -> Tuple[np.ndarray, np.ndarray]:
    if curr is None or len(curr) == 0:
        return np.empty((0, 4), dtype=float), prev
    if prev is None or len(prev) == 0:
        return curr.astype(float), curr.astype(float)

    prev_list = prev.copy().tolist()
    smoothed = []
    used_prev = [False] * len(prev_list)
    for c in curr:
        best_iou, best_j = 0.0, -1
        for j, p in enumerate(prev_list):
            if used_prev[j]:
                continue
            iou = iou_xyxy(np.array(p), c)
            if iou > best_iou:
                best_iou, best_j = iou, j
        if best_j >= 0 and best_iou >= iou_thresh:
            p = np.array(prev_list[best_j], dtype=float)
            s = beta * p + (1.0 - beta) * c.astype(float)
            smoothed.append(s)
            used_prev[best_j] = True
        else:
            smoothed.append(c.astype(float))
    smoothed_arr = np.vstack(smoothed) if smoothed else np.empty((0, 4), dtype=float)
    return smoothed_arr, smoothed_arr


def draw_rounded_tag(bgr_image: np.ndarray, text: str, center_x: int, top_y: int, alpha: float = 1.0, pad_x: int = 10, pad_y: int = 6, radius: int = 8, font_size: int = 28) -> np.ndarray:
    if Image is None or ImageFont is None:
        return bgr_image
    font_path = find_georgian_font()
    if font_path is None:
        return bgr_image

    rgba = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGBA)
    pil_img = Image.fromarray(rgba)
    draw = ImageDraw.Draw(pil_img)
    try:
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        return bgr_image

    # Measure text
    tb = draw.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    w, h = pil_img.size
    tag_w, tag_h = tw + pad_x * 2, th + pad_y * 2
    x1 = int(center_x - tag_w / 2)
    y1 = max(0, top_y - tag_h)
    x2, y2 = x1 + tag_w, y1 + tag_h
    # Clamp
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w - 1, x2), min(h - 1, y2)

    # Build overlay for rounded rectangle with shadow
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    o = ImageDraw.Draw(overlay)
    shadow_alpha = int(80 * max(0.0, min(1.0, alpha)))
    back_alpha = int(140 * max(0.0, min(1.0, alpha)))
    # Shadow
    o.rounded_rectangle([x1 + 2, y1 + 2, x2 + 2, y2 + 2], radius=radius + 2, fill=(0, 0, 0, shadow_alpha))
    # Background
    o.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=(0, 0, 0, back_alpha))
    # Paste overlay
    pil_img = Image.alpha_composite(pil_img, overlay)
    draw = ImageDraw.Draw(pil_img)

    # Text in bright green with thin black stroke
    tx = x1 + pad_x
    ty = y1 + pad_y
    draw.text((tx, ty), text, font=font, fill=(0, 255, 127, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))

    out = cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGBA2BGR)
    return out


def _area(box: np.ndarray) -> float:
    return float(max(0, box[2] - box[0]) * max(0, box[3] - box[1]))


def _match_tracks_to_dets(tracks: list, dets: np.ndarray, iou_thresh: float = 0.3) -> Tuple[list, set, set]:
    matches = []  # (ti, di)
    if dets is None or len(dets) == 0:
        return matches, set(), set(range(len(tracks)))
    used_d = set()
    used_t = set()
    for ti, t in enumerate(tracks):
        best_d, best_iou = -1, 0.0
        for di, d in enumerate(dets):
            if di in used_d:
                continue
            iou = iou_xyxy(np.array(t["bbox"]), d)
            if iou > best_iou:
                best_iou, best_d = iou, di
        if best_iou >= iou_thresh and best_d >= 0:
            matches.append((ti, best_d))
            used_d.add(best_d)
            used_t.add(ti)
    unmatched_d = set(range(len(dets))) - used_d
    unmatched_t = set(range(len(tracks))) - used_t
    return matches, unmatched_d, unmatched_t


def main() -> None:
    # Constants for persistence and fade behavior
    SHOW_AFTER_N = 6  # require 6 consecutive hits before showing
    HOLD_MS = 6000    # keep the label 6.0s after the last_seen time
    FADE_MS = 3000    # then fade out over 3.0s
    HIDE_AFTER_N = 20 # require 20 consecutive misses to fully hide
    TOP_N = 2         # max 2 boxes on screen
    DRAW_INTERVAL = 0.12  # throttle overlay drawing to ~8-10 FPS
    MIN_FRAME_DURATION = 4.0  # minimum time to keep frame visible (seconds)
    DETECTION_COOLDOWN = 2.0  # cooldown between new detections (seconds)
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=r"runs\detect\train3\weights\best.pt")
    parser.add_argument("--source", default=0, type=int)
    parser.add_argument("--imgsz", default=960, type=int)
    parser.add_argument("--conf", default=0.25, type=float)
    parser.add_argument("--device", default=0)
    parser.add_argument("--title", default="Branch Detector - გადაჭერი აქ")
    parser.add_argument("--maxk", type=int, default=2)
    parser.add_argument("--smooth", type=float, default=0.7, help="EMA smoothing factor beta (0..1)")
    parser.add_argument("--overlay_fps", type=float, default=10.0)
    parser.add_argument("--track_persist", type=int, default=3, help="frames required before showing tag")
    parser.add_argument("--track_forget", type=int, default=10, help="frames to keep track without match")
    parser.add_argument("--process_stride", type=int, default=2, help="process every Nth frame; reuse results between")
    parser.add_argument("--label_hold_s", type=float, default=3.5, help="seconds to keep label fully visible after last seen")
    parser.add_argument("--label_fade_s", type=float, default=1.5, help="seconds to fade label out after hold")
    parser.add_argument("--alpha_ease", type=float, default=0.25, help="easing toward target alpha (0..1)")
    args = parser.parse_args()

    model = YOLO(args.model)

    use_cuda = False
    if torch is not None and torch.cuda.is_available():
        try:
            torch.cuda.set_device(int(args.device) if str(args.device).isdigit() else 0)
            use_cuda = True
        except Exception:
            use_cuda = False

    # Prefer DirectShow on Windows to avoid MSMF grabFrame errors
    cap = cv2.VideoCapture(args.source, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera source {args.source}")

    cv2.namedWindow(args.title, cv2.WINDOW_NORMAL)

    try:
        # Fixed position tracks: {bbox, hits, misses, last_seen, visible, locked, created_time, fade_in_progress}
        fixed_tracks = []
        frame_idx = 0
        last_draw_time = 0.0
        last_detection_time = 0.0
        
        while True:
            ok, frame = cap.read()
            if not ok:
                cv2.waitKey(10)
                continue

            run_det = (frame_idx % max(1, args.process_stride)) == 0
            if run_det:
                results = model.predict(
                    source=frame,
                    imgsz=args.imgsz,
                    conf=args.conf,
                    device=args.device if use_cuda else "cpu",
                    half=use_cuda,
                    verbose=False,
                    stream=False,
                )
                frame_idx += 1
            else:
                # Reuse last results object
                results = results  # type: ignore  # keep previous
                frame_idx += 1

            # Get current detections
            curr_xyxy = None
            if results and getattr(results[0], "boxes", None) is not None and results[0].boxes is not None:
                curr_xyxy = results[0].boxes.xyxy.cpu().numpy()

            now = time.time()
            
            # Only add new tracks if we have less than TOP_N fixed tracks and enough time has passed
            can_add_new = (len(fixed_tracks) < TOP_N and 
                          curr_xyxy is not None and 
                          len(curr_xyxy) > 0 and 
                          (now - last_detection_time) >= DETECTION_COOLDOWN)
            
            if can_add_new:
                # Check if any current detection is far enough from existing fixed tracks
                new_detections = []
                for det in curr_xyxy:
                    is_new = True
                    for track in fixed_tracks:
                        if iou_xyxy(track["bbox"], det) > 0.3:  # Too close to existing track
                            is_new = False
                            break
                    if is_new:
                        new_detections.append(det)
                
                # Add new detections as fixed tracks (up to TOP_N limit)
                for det in new_detections[:TOP_N - len(fixed_tracks)]:
                    fixed_tracks.append({
                        "bbox": det.astype(float),
                        "hits": 1,
                        "misses": 0,
                        "last_seen": now,
                        "visible": True,
                        "locked": True,  # Position is fixed
                        "created_time": now,
                        "fade_in_progress": True,
                    })
                    last_detection_time = now
            
            # Update existing tracks only for hit/miss counting (positions stay completely fixed)
            if curr_xyxy is not None and len(curr_xyxy) > 0:
                for track in fixed_tracks:
                    # Only check for matches, never update bbox position
                    best_iou = 0.0
                    for det in curr_xyxy:
                        iou = iou_xyxy(track["bbox"], det)
                        if iou > best_iou:
                            best_iou = iou
                    
                    if best_iou >= 0.3:  # Match found
                        track["hits"] += 1
                        track["misses"] = 0
                        track["last_seen"] = now
                    else:  # No match
                        track["misses"] += 1
            else:
                # No detections, increment misses for all tracks
                for track in fixed_tracks:
                    track["misses"] += 1
            
            # Remove tracks that have too many misses or are too old
            keep_tracks = []
            for track in fixed_tracks:
                age = now - track["created_time"]
                if track["misses"] < HIDE_AFTER_N and age < (MIN_FRAME_DURATION + HOLD_MS + FADE_MS) / 1000.0:
                    keep_tracks.append(track)
            fixed_tracks = keep_tracks

            # Draw boxes without labels or confidences
            plotted = results[0].plot(labels=False, conf=False) if results else frame

            # Draw fixed tracks (always draw, no throttling for stability)
            for track in fixed_tracks:
                x1, y1, x2, y2 = track["bbox"].astype(int)
                
                # Calculate alpha based on hold + fade timing with smooth transition
                age_ms = (now - track["last_seen"]) * 1000.0
                if age_ms <= HOLD_MS:
                    alpha = 1.0
                else:
                    # Smooth fade using ease-out curve for more natural appearance
                    fade_progress = (age_ms - HOLD_MS) / FADE_MS
                    fade_progress = min(1.0, fade_progress)
                    # Ease-out curve: 1 - (1-t)^2 for smoother fade
                    alpha = max(0.0, 1.0 - fade_progress * fade_progress)
                
                # Only draw if alpha > 0
                if alpha > 0.01:
                    # Center guide line - fixed position, no flickering
                    cy = int((y1 + y2) / 2)
                    # Use thicker line for better visibility and stability
                    cv2.line(plotted, (int(x1), cy), (int(x2), cy), (127, 255, 0), 3)
                    
                    # Georgian tag above box with computed alpha (position locked)
                    cx = int((x1 + x2) / 2)
                    plotted = draw_rounded_tag(plotted, "გადაჭერი აქ", center_x=cx, top_y=y1, alpha=alpha, font_size=30)

            cv2.imshow(args.title, plotted)
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()



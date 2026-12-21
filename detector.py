"""Strict custom YOLOv8 inference; no synthetic or external detection fallback."""
import os, shutil, uuid, logging
from datetime import datetime
from config import (
    MODEL_PATH, CLASS_NAMES,
    CONF_THRESHOLD, IOU_THRESHOLD, IMAGE_SIZE,
    ANNOTATED_DIR,
)

# Box colors per class
COLORS = {
    0: (52,  152, 219),   # Longitudinal Crack — blue
    1: (46,  204, 113),   # Transverse Crack   — green
    2: (243, 156,  18),   # Alligator Crack    — orange
    3: (231,  76,  60),   # Pothole            — red
}


# ──────────────────────────────────────────────────────────────
# PUBLIC API
# ──────────────────────────────────────────────────────────────

from functools import lru_cache
from threading import Lock
from time import perf_counter
from pathlib import Path
from PIL import Image

_MODEL_LOCK = Lock()
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 25_000_000

@lru_cache(maxsize=1)
def load_model(model_path: str = MODEL_PATH):
    """Load trusted, custom road-damage weights once per worker."""
    from ultralytics import YOLO
    if not Path(model_path).is_file():
        raise FileNotFoundError("Custom model unavailable; install models/best.pt.")
    model = YOLO(model_path)
    expected = {0: "longitudinal_crack", 1: "transverse_crack",
                2: "alligator_crack", 3: "pothole"}
    actual = {int(k): str(v).lower().replace(" ", "_") for k, v in model.names.items()}
    rdd_names = {0: "d00", 1: "d10", 2: "d20", 3: "d40"}
    if actual not in (expected, rdd_names):
        raise ValueError("Model classes do not match the trained road-damage model.")
    return model


def _error_result(message, image_path=""):
    return {"damage_type": "Error", "class_id": -1, "confidence": 0.0,
            "damage_coverage_pct": 0.0, "num_detections": 0, "all_detections": [],
            "annotated_image_path": "", "original_image_path": image_path or "",
            "image_width": 0, "image_height": 0, "source": "unavailable",
            "inference_ms": 0.0, "error": message}


def detect(image_path: str) -> dict:
    """Run genuine custom YOLO inference; never invent detections."""
    if not image_path or not Path(image_path).is_file():
        return _error_result("Image missing.")
    try:
        if Path(image_path).stat().st_size > MAX_IMAGE_BYTES:
            return _error_result("Image exceeds 10 MB.")
        with Image.open(image_path) as img:
            if img.format not in ("JPEG", "PNG", "WEBP"):
                return _error_result("Use JPEG, PNG or WebP.")
            if img.width * img.height > MAX_PIXELS:
                return _error_result("Image exceeds 25 megapixels.")
            img.verify()
    except Exception:
        return _error_result("Invalid or corrupted image.")
    try:
        if not Path(MODEL_PATH).is_file():
            return _error_result("Custom model unavailable; install models/best.pt.")
        with _MODEL_LOCK:
            start = perf_counter()
            result = _run_yolo(MODEL_PATH, image_path, image_path)
            result["inference_ms"] = round((perf_counter() - start) * 1000, 1)
        return result
    except Exception:
        logging.exception("Custom model inference failed")
        return _error_result("Custom model inference failed. Check server logs and model compatibility.")


def _run_yolo(model_path: str, image_path: str, original_path: str) -> dict:
    from PIL import Image as PILImage

    model = load_model(model_path)
    results = model.predict(
        source=image_path,
        conf=CONF_THRESHOLD,   # 0.15 — fixed from 0.40
        iou=IOU_THRESHOLD,     # 0.45 — fixed from 0.70
        imgsz=IMAGE_SIZE,
        verbose=False,
        device="cpu",
        augment=False,         # no TTA for speed
    )

    r       = results[0]
    pil_img = PILImage.open(image_path)
    img_w, img_h = pil_img.size
    total_area   = img_w * img_h

    all_dets = []
    total_bbox_area = 0.0

    if r.boxes is not None and len(r.boxes) > 0:
        for box in r.boxes:
            cls_id = int(box.cls[0].item())
            if cls_id not in CLASS_NAMES:
                continue
            conf = float(box.conf[0].item())
            x1, y1, x2, y2 = [round(v) for v in box.xyxy[0].tolist()]
            area = (x2 - x1) * (y2 - y1)
            total_bbox_area += area
            all_dets.append({
                "class_id":   cls_id,
                "class_name": CLASS_NAMES[cls_id],
                "confidence": round(conf, 4),
                "bbox":       [x1, y1, x2, y2],
                "bbox_area":  round(area),
            })

    coverage = min(100.0, total_bbox_area / total_area * 100) if total_area > 0 else 0.0

    if all_dets:
        # Classification follows confidence, not a hard-coded pothole preference.
        all_dets.sort(key=lambda d: -d["confidence"])
        dom        = all_dets[0]
        damage_type = dom["class_name"]
        class_id    = dom["class_id"]
        confidence  = dom["confidence"]
    else:
        damage_type = "No Damage"
        class_id    = -1
        confidence  = 0.0

    # Save annotated image using YOLO's built-in plotter
    annot_path = _new_annot_path()
    try:
        frame = r.plot()
        from PIL import Image as PILImage
        PILImage.fromarray(frame[:, :, ::-1]).save(annot_path)
    except Exception:
        shutil.copy2(image_path, annot_path)

    return {
        "damage_type":          damage_type,
        "class_id":             class_id,
        "confidence":           confidence,
        "damage_coverage_pct":  round(coverage, 2),
        "num_detections":       len(all_dets),
        "all_detections":       all_dets,
        "annotated_image_path": annot_path,
        "original_image_path":  original_path,
        "image_width":          img_w,
        "image_height":         img_h,
        "error":                "",
        "source":               "yolo",
    }


# ──────────────────────────────────────────────────────────────
# DRAW BOUNDING BOXES
# ──────────────────────────────────────────────────────────────

def _draw_boxes(image_path: str, detections: list,
                dominant_type: str, confidence: float) -> str:
    annot_path = _new_annot_path()
    try:
        from PIL import Image as PILImage, ImageDraw

        img  = PILImage.open(image_path).convert("RGB")
        draw = ImageDraw.Draw(img)
        img_w, img_h = img.size

        if not detections:
            draw.rectangle([5, 5, 260, 38], fill=(40, 167, 69))
            draw.text((10, 10), "✓ No Road Damage Detected", fill=(255,255,255))
            img.save(annot_path); return annot_path

        for i, det in enumerate(detections):
            bbox   = det.get("bbox", [])
            cls_id = det.get("class_id", 3)
            name   = det.get("class_name", "Unknown")
            conf   = det.get("confidence", 0.0)
            color  = COLORS.get(cls_id, (128,128,128))

            if len(bbox) == 4:
                x1,y1,x2,y2 = bbox
                x1=max(0,min(x1,img_w-1)); y1=max(0,min(y1,img_h-1))
                x2=max(x1+10,min(x2,img_w)); y2=max(y1+10,min(y2,img_h))
                # Draw 3px thick border
                for t in range(3):
                    draw.rectangle([x1-t,y1-t,x2+t,y2+t], outline=color)
                # Label
                label  = f"#{i+1} {name} {conf:.0%}"
                lw     = len(label)*7+10
                label_y= max(0, y1-22)
                draw.rectangle([x1, label_y, x1+lw, label_y+22], fill=color)
                draw.text((x1+4, label_y+3), label, fill=(255,255,255))

        # Summary bar
        summary = (f"Detected: {len(detections)} | "
                   f"Primary: {dominant_type} ({confidence:.0%})")
        bw = min(len(summary)*7+20, img_w)
        draw.rectangle([0,0,bw,30], fill=(26,58,92))
        draw.text((10,7), summary, fill=(255,255,255))

        img.save(annot_path, quality=95)
    except Exception as e:
        print(f"⚠️  Draw boxes error: {e}")
        try: shutil.copy2(image_path, annot_path)
        except: pass
    return annot_path


def _new_annot_path() -> str:
    os.makedirs(ANNOTATED_DIR, exist_ok=True)
    name = f"annot_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}.jpg"
    return os.path.join(ANNOTATED_DIR, name)


# ──────────────────────────────────────────────────────────────
# QUICK TEST
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    test_image = sys.argv[1] if len(sys.argv) > 1 else None
    if not test_image:
        from PIL import Image as PILImage
        test_image = "/tmp/test_road.jpg"
        PILImage.new("RGB",(640,480),color=(90,90,85)).save(test_image)
        print(f"Created dummy test image: {test_image}")

    print(f"\nRunning detect() on: {test_image}")
    result = detect(test_image)
    print(f"\n{'='*50}")
    print(f"Damage Type:   {result['damage_type']}")
    print(f"Confidence:    {result['confidence']:.1%}")
    print(f"Coverage:      {result['damage_coverage_pct']:.1f}%")
    print(f"Detections:    {result['num_detections']}")
    print(f"Source:        {result.get('source','unknown')}")
    print(f"Error:         '{result['error']}'")
    for i,d in enumerate(result['all_detections']):
        print(f"  [{i+1}] {d['class_name']} conf={d['confidence']:.0%} bbox={d['bbox']}")
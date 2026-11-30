"""Bước 2 · Chạy YOLOv8n trên toàn bộ ảnh dev + pool, chỉ lớp person.

- Đọc data/split.json (KHÔNG đọc nhãn)
- YOLO("yolov8n.pt"), conf=0.05, classes=[0], GPU nếu có
- Ghi data/preds.json: {image_id: [[x1, y1, x2, y2, conf], ...]} theo pixel ảnh gốc

Chạy:  python 02_detect.py              (đầy đủ)
       python 02_detect.py --limit 20   (thử 20 ảnh, ghi ra data/preds_test.json)
"""
import argparse
import json
import sys
import time
from pathlib import Path

import torch
from ultralytics import YOLO

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
IMG = DATA / "val2017"
CONF = 0.05
BATCH = 16


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="Chỉ chạy N ảnh đầu (thử nhanh)")
    args = ap.parse_args()

    split = json.loads((DATA / "split.json").read_text(encoding="utf-8"))
    items = split["dev"] + split["pool"]
    if args.limit:
        items = items[:args.limit]
    out = DATA / ("preds_test.json" if args.limit else "preds.json")

    device = 0 if torch.cuda.is_available() else "cpu"
    print(f"Thiết bị: {torch.cuda.get_device_name(0) if device == 0 else 'CPU'}")
    model = YOLO("yolov8n.pt")

    preds = {}
    t0 = time.time()
    for start in range(0, len(items), BATCH):
        chunk = items[start:start + BATCH]
        paths = [str(IMG / it["file"]) for it in chunk]
        results = model.predict(paths, conf=CONF, classes=[0], device=device,
                                verbose=False)
        for it, r in zip(chunk, results):
            boxes = r.boxes
            xyxy = boxes.xyxy.cpu().tolist()  # đã quy về kích thước ảnh gốc
            confs = boxes.conf.cpu().tolist()
            preds[str(it["image_id"])] = [
                [round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2), round(c, 4)]
                for (x1, y1, x2, y2), c in zip(xyxy, confs)
            ]
        done = start + len(chunk)
        el = time.time() - t0
        print(f"  {done}/{len(items)}  {el:6.1f}s  ({done / el:.1f} ảnh/s)", flush=True)

    total = time.time() - t0
    n_box = sum(len(v) for v in preds.values())
    out.write_text(json.dumps(preds), encoding="utf-8")
    print(f"Xong {len(preds)} ảnh, {n_box} box person trong {total:.1f}s "
          f"→ {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""Bước 4 · Chấm điểm xác minh sau khi khoá danh sách (Đề A).

- Đọc data/instances_val2017.json, data/preds.json, evidence/selected.csv (và data/split.json).
- Người nhỏ: nhãn category person (id=1), iscrowd=0, đổi [x,y,w,h] -> [x1,y1,x2,y2], h < 32 px.
- Dự đoán hợp lệ: box trong preds.json có conf >= 0.30.
- Ghép tham lam 1-1 theo IoU giảm dần; người nhỏ không khớp IoU >= 0.50 là bị bỏ sót.
- verified = true nếu ảnh có >= 1 người nhỏ bị bỏ sót, ngược lại false.
  Ảnh xuất hiện ở cả hai danh sách dùng chung một kết quả xác minh.

Chạy:
  python 04_verify.py              (chấm selected.csv, cập nhật verified + ghi data/verify_details.json)
  python 04_verify.py --split dev  (chấm 500 ảnh dev để kiểm chứng tín hiệu proposed, KHÔNG ghi file)
"""
import argparse
import csv
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ANN_PATH = DATA / "instances_val2017.json"
PREDS_PATH = DATA / "preds.json"
SPLIT_PATH = DATA / "split.json"
SELECTED_PATH = ROOT / "evidence" / "selected.csv"
DETAILS_PATH = DATA / "verify_details.json"

PERSON_CAT_ID = 1
MAX_H = 32.0
CONF_LO = 0.05
CONF_VALID = 0.30
IOU_THRESH = 0.50


def compute_iou(a: list[float], b: list[float]) -> float:
    """Tính IoU giữa hai khung bao [x1, y1, x2, y2]."""
    ix1 = max(a[0], b[0])
    iy1 = max(a[1], b[1])
    ix2 = min(a[2], b[2])
    iy2 = min(a[3], b[3])
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


def load_small_person_gt(ann_path: Path) -> dict[int, list[list[float]]]:
    """Đọc nhãn COCO và trích xuất các box person (id=1, iscrowd=0, h < 32) dạng [x1, y1, x2, y2]."""
    coco = json.loads(ann_path.read_text(encoding="utf-8"))
    small_gt: dict[int, list[list[float]]] = {}
    for ann in coco["annotations"]:
        if ann["category_id"] != PERSON_CAT_ID:
            continue
        if ann.get("iscrowd", 0) != 0:
            continue
        x, y, w, h = ann["bbox"]
        if h < MAX_H:
            box = [round(x, 2), round(y, 2), round(x + w, 2), round(y + h, 2)]
            small_gt.setdefault(ann["image_id"], []).append(box)
    return small_gt


def evaluate_image(
    image_id: int,
    small_gt_boxes: list[list[float]],
    raw_preds: list[list[float]],
) -> dict:
    """Đối chiếu tham lam 1-1 theo IoU giảm dần giữa người nhỏ GT và dự đoán hợp lệ (conf >= 0.30)."""
    valid_preds = [b for b in raw_preds if b[4] >= CONF_VALID]
    low_conf_small_preds = [
        b for b in raw_preds if (b[3] - b[1]) < MAX_H and CONF_LO <= b[4] < CONF_VALID
    ]

    candidate_pairs = []
    for gi, gbox in enumerate(small_gt_boxes):
        for pi, pbox in enumerate(valid_preds):
            iou = compute_iou(gbox, pbox[:4])
            if iou >= IOU_THRESH:
                candidate_pairs.append((iou, pbox[4], -gi, -pi, gi, pi))

    candidate_pairs.sort(reverse=True)
    matched_gt_idx: set[int] = set()
    matched_pred_idx: set[int] = set()
    for _, _, _, _, gi, pi in candidate_pairs:
        if gi not in matched_gt_idx and pi not in matched_pred_idx:
            matched_gt_idx.add(gi)
            matched_pred_idx.add(pi)

    missed_gt = [small_gt_boxes[i] for i in range(len(small_gt_boxes)) if i not in matched_gt_idx]
    matched_gt = [small_gt_boxes[i] for i in range(len(small_gt_boxes)) if i in matched_gt_idx]

    return {
        "image_id": image_id,
        "verified": len(missed_gt) >= 1,
        "small_gt": small_gt_boxes,
        "missed_gt": missed_gt,
        "matched_gt": matched_gt,
        "valid_preds": valid_preds,
        "low_conf_small_preds": low_conf_small_preds,
    }


def run_dev(small_gt_by_id: dict[int, list[list[float]]], preds: dict, split: dict) -> None:
    """Chấm 500 ảnh dev để so sánh tỷ lệ bỏ sót giữa nhóm score proposed > 0 và score = 0."""
    dev_items = split["dev"]
    pos_total, pos_hit = 0, 0
    zero_total, zero_hit = 0, 0

    for it in dev_items:
        img_id = it["image_id"]
        raw_preds = preds.get(str(img_id), [])
        res = evaluate_image(img_id, small_gt_by_id.get(img_id, []), raw_preds)
        has_signal = len(res["low_conf_small_preds"]) > 0
        if has_signal:
            pos_total += 1
            if res["verified"]:
                pos_hit += 1
        else:
            zero_total += 1
            if res["verified"]:
                zero_hit += 1

    dev_total = len(dev_items)
    dev_hit = pos_hit + zero_hit
    pos_rate = (100.0 * pos_hit / pos_total) if pos_total else 0.0
    zero_rate = (100.0 * zero_hit / zero_total) if zero_total else 0.0
    dev_rate = (100.0 * dev_hit / dev_total) if dev_total else 0.0

    print("=== KẾT QUẢ KIỂM CHỨNG TRÊN TẬP DEV (KHÔNG GHI FILE) ===")
    print(f"Tổng tập dev:              {dev_hit:3d}/{dev_total} ({dev_rate:.2f}%) ảnh có người nhỏ bị bỏ sót")
    print(f"Nhóm score proposed > 0:   {pos_hit:3d}/{pos_total} ({pos_rate:.2f}%)")
    print(f"Nhóm score proposed = 0:   {zero_hit:3d}/{zero_total} ({zero_rate:.2f}%)")
    print(f"Chênh lệch (score>0 - =0): {pos_rate - zero_rate:+.2f} điểm phần trăm")


def run_pool(small_gt_by_id: dict[int, list[list[float]]], preds: dict, split: dict) -> None:
    """Chấm các ảnh trong evidence/selected.csv, điền verified và ghi data/verify_details.json."""
    pool_info = {it["image_id"]: it for it in split["pool"]}

    with SELECTED_PATH.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    if fieldnames != ["method", "rank", "sample_id", "verified", "reference"]:
        sys.exit(f"Header selected.csv không đúng chuẩn: {fieldnames}")

    details: dict[str, dict] = {}
    for row in rows:
        sample_id = row["sample_id"]
        if not sample_id.startswith("coco-"):
            sys.exit(f"sample_id không hợp lệ: {sample_id}")
        img_id = int(sample_id.split("-", 1)[1])
        if img_id not in pool_info:
            sys.exit(f"Ảnh {sample_id} không nằm trong tập pool của split.json!")

        if sample_id not in details:
            res = evaluate_image(img_id, small_gt_by_id.get(img_id, []), preds.get(str(img_id), []))
            meta = pool_info[img_id]
            details[sample_id] = {
                "sample_id": sample_id,
                "image_id": img_id,
                "file": meta["file"],
                "width": meta["width"],
                "height": meta["height"],
                "license": meta["license"],
                "license_url": meta["license_url"],
                "flickr_url": meta["flickr_url"],
                "methods": [],
                "verified": res["verified"],
                "small_gt": res["small_gt"],
                "missed_gt": res["missed_gt"],
                "matched_gt": res["matched_gt"],
                "valid_preds": res["valid_preds"],
                "low_conf_small_preds": res["low_conf_small_preds"],
            }
        if row["method"] not in details[sample_id]["methods"]:
            details[sample_id]["methods"].append(row["method"])

        row["verified"] = "true" if details[sample_id]["verified"] else "false"

    with SELECTED_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    DETAILS_PATH.write_text(
        json.dumps(details, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    stats = {}
    for method in ("baseline", "proposed"):
        m_rows = [r for r in rows if r["method"] == method]
        hits = sum(1 for r in m_rows if r["verified"] == "true")
        total = len(m_rows)
        rate = (100.0 * hits / total) if total else 0.0
        stats[method] = (hits, total, rate)

    b_hits, b_tot, b_rate = stats["baseline"]
    p_hits, p_tot, p_rate = stats["proposed"]
    diff_pp = p_rate - b_rate
    overlaps = [sid for sid, d in details.items() if len(d["methods"]) > 1]

    overlap_str = ", ".join(f"{s}={details[s]['verified']}" for s in overlaps)
    print("=== KẾT QUẢ CHẤM ĐIỂM TRÊN POOL (SAU KHOÁ DANH SÁCH) ===")
    print(f"Baseline:  {b_hits:2d}/{b_tot} ({b_rate:.2f}%)")
    print(f"Proposed:  {p_hits:2d}/{p_tot} ({p_rate:.2f}%)")
    print(f"Chênh lệch (proposed - baseline): {diff_pp:+.2f} điểm phần trăm")
    print(f"Tổng số ảnh duy nhất đã kiểm: {len(details)} (trùng {len(overlaps)} ảnh: {overlap_str})")
    print(f"Đã cập nhật {SELECTED_PATH.relative_to(ROOT)} và ghi {DETAILS_PATH.relative_to(ROOT)}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Chấm điểm xác minh người nhỏ bị bỏ sót (Đề A).")
    ap.add_argument(
        "--split",
        choices=["pool", "dev"],
        default="pool",
        help="Chọn 'dev' để kiểm chứng tín hiệu trên 500 ảnh dev (không ghi file); mặc định 'pool'.",
    )
    args = ap.parse_args()

    for p in (ANN_PATH, PREDS_PATH, SPLIT_PATH):
        if not p.exists():
            sys.exit(f"Thiếu tệp bắt buộc: {p.relative_to(ROOT)}")

    small_gt_by_id = load_small_person_gt(ANN_PATH)
    preds = json.loads(PREDS_PATH.read_text(encoding="utf-8"))
    split = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))

    if args.split == "dev":
        run_dev(small_gt_by_id, preds, split)
    else:
        run_pool(small_gt_by_id, preds, split)


if __name__ == "__main__":
    main()

"""Bước 3 · Chọn K ảnh từ pool cho hai cách, CHƯA nhìn nhãn.

Chỉ đọc data/split.json (danh sách pool) và data/preds.json (dự đoán YOLOv8n).
TUYỆT ĐỐI không đọc data/instances_val2017.json hay bất kỳ nhãn nào của pool.

- baseline: random.Random(42).sample(pool_ids, K)
- proposed: với mỗi ảnh, đếm số box cao < 32 px và 0.05 <= conf < 0.30
  (người nhỏ mà detector "lưỡng lự" → dễ là ca bỏ sót ở ngưỡng 0.30);
  xếp giảm dần theo số đếm, hoà thì theo tổng conf của các box đó; lấy top K.

Ghi evidence/selected.csv (verified để trống, điền sau khi khoá danh sách).
"""
import csv
import json
import random
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "evidence" / "selected.csv"
K = 50
SEED = 42
MAX_H = 32
CONF_LO, CONF_HI = 0.05, 0.30


def score(boxes):
    hits = [b for b in boxes if (b[3] - b[1]) < MAX_H and CONF_LO <= b[4] < CONF_HI]
    return len(hits), sum(b[4] for b in hits)


def main():
    split = json.loads((DATA / "split.json").read_text(encoding="utf-8"))
    preds = json.loads((DATA / "preds.json").read_text(encoding="utf-8"))
    pool_ids = [it["image_id"] for it in split["pool"]]
    missing = [i for i in pool_ids if str(i) not in preds]
    if missing:
        sys.exit(f"preds.json thiếu {len(missing)} ảnh pool, chạy lại 02_detect.py")

    baseline = random.Random(SEED).sample(pool_ids, K)

    scores = {i: score(preds[str(i)]) for i in pool_ids}
    # sorted ổn định: hoà cả count và tổng conf thì giữ thứ tự image_id trong pool
    proposed = sorted(pool_ids, key=lambda i: scores[i], reverse=True)[:K]

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["method", "rank", "sample_id", "verified", "reference"])
        for method, ids in (("baseline", baseline), ("proposed", proposed)):
            for rank, i in enumerate(ids, 1):
                w.writerow([method, rank, f"coco-{i:012d}", "", "README.md"])

    n_pos = sum(1 for s in scores.values() if s[0] > 0)
    overlap = set(baseline) & set(proposed)
    print(f"Pool: {len(pool_ids)} ảnh; có score > 0: {n_pos}")
    print(f"Proposed: score top-1 = {scores[proposed[0]][0]}, "
          f"top-{K} = {scores[proposed[-1]][0]}")
    print(f"Trùng giữa baseline và proposed: {len(overlap)} ảnh")
    print(f"Đã ghi {OUT.relative_to(ROOT)} ({2 * K} dòng)")


if __name__ == "__main__":
    main()

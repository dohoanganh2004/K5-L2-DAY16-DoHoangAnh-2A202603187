"""Bước 6 · Tạo data_manifest.csv cho toàn bộ mẫu trong evidence/selected.csv (Đề A).

- Đọc data/split.json và evidence/selected.csv.
- Giữ nguyên header chuẩn của data_manifest.csv, mỗi sample_id duy nhất 1 dòng (UTF-8).
"""
import csv
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
SPLIT_PATH = ROOT / "data" / "split.json"
SELECTED_PATH = ROOT / "evidence" / "selected.csv"
MANIFEST_PATH = ROOT / "data_manifest.csv"

EXPECTED_HEADER = [
    "sample_id",
    "source_name",
    "source_url",
    "source_version",
    "source_item_id",
    "access_date",
    "license_ref",
    "rights_status",
    "approved_use",
    "rights_checked_on",
    "rights_checked_by",
    "share_allowed",
    "transformations",
    "checksum",
    "role",
    "group_id",
]

RIGHTS_CHECKED_BY = "Bùi Văn Thắng"


def main() -> None:
    split = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    access_date = split["access_date"]
    pool_by_id = {it["image_id"]: it for it in split["pool"]}

    with SELECTED_PATH.open("r", newline="", encoding="utf-8") as f:
        selected_rows = list(csv.DictReader(f))

    seen_ids: list[str] = []
    seen_set: set[str] = set()
    for row in selected_rows:
        sid = row["sample_id"]
        if sid not in seen_set:
            seen_set.add(sid)
            seen_ids.append(sid)

    with MANIFEST_PATH.open("r", newline="", encoding="utf-8") as f:
        existing_header = next(csv.reader(f))
    if existing_header != EXPECTED_HEADER:
        sys.exit(f"Header data_manifest.csv không khớp chuẩn: {existing_header}")

    manifest_rows = []
    for sid in seen_ids:
        img_id = int(sid.split("-", 1)[1])
        if img_id not in pool_by_id:
            sys.exit(f"Không tìm thấy {sid} trong split['pool']!")
        it = pool_by_id[img_id]
        manifest_rows.append(
            {
                "sample_id": sid,
                "source_name": "COCO 2017",
                "source_url": f"http://images.cocodataset.org/val2017/{it['file']}",
                "source_version": "val2017",
                "source_item_id": str(img_id),
                "access_date": access_date,
                "license_ref": f"{it['license']} ({it['license_url']}); annotations CC BY 4.0",
                "rights_status": "allowed",
                "approved_use": "lab",
                "rights_checked_on": access_date,
                "rights_checked_by": RIGHTS_CHECKED_BY,
                "share_allowed": "yes",
                "transformations": "none",
                "checksum": f"sha256:{it['sha256']}",
                "role": "pool",
                "group_id": f"coco-scene-{img_id}",
            }
        )

    with MANIFEST_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=EXPECTED_HEADER)
        writer.writeheader()
        writer.writerows(manifest_rows)

    print(f"Đã ghi {len(manifest_rows)} dòng vào {MANIFEST_PATH.relative_to(ROOT)} (UTF-8).")


if __name__ == "__main__":
    main()

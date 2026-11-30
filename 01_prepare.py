"""Bước 1 · Chuẩn bị dữ liệu cho đề A.

- Tải nhãn COCO val2017 (~240 MB), chỉ giải nén instances_val2017.json
- Chia theo image_id: 500 ảnh đầu = dev, 2000 ảnh kế tiếp = pool (chốt TRƯỚC mọi bước khác)
- Tải ảnh lẻ của dev + pool vào data/val2017/ (~400 MB)
- Ghi data/split.json: id, file, kích thước, giấy phép, sha256. KHÔNG ghi nhãn người
  để các bước chọn ảnh không vô tình nhìn thấy nhãn của pool.

Chạy:  python 01_prepare.py            (đầy đủ 500 + 2000)
       python 01_prepare.py --test     (thử nhanh 20 + 30 ảnh, ghi ra data/split_test.json)
"""
import argparse
import hashlib
import json
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
IMG = DATA / "val2017"
ZIP = DATA / "annotations_trainval2017.zip"
ANN = DATA / "instances_val2017.json"
ANN_URL = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
IMG_URL = "http://images.cocodataset.org/val2017/{}"


def download(url: str, dest: Path) -> None:
    tmp = dest.with_name(dest.name + ".part")
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.replace(dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="Thử nhanh với 20 dev + 30 pool")
    ap.add_argument("--n-dev", type=int, default=500)
    ap.add_argument("--n-pool", type=int, default=2000)
    args = ap.parse_args()
    n_dev, n_pool = (20, 30) if args.test else (args.n_dev, args.n_pool)

    IMG.mkdir(parents=True, exist_ok=True)

    # 1. Nhãn
    if not ANN.exists():
        if not ZIP.exists():
            print("Tải nhãn COCO (~240 MB)...")
            download(ANN_URL, ZIP)
        with zipfile.ZipFile(ZIP) as z:
            ANN.write_bytes(z.read("annotations/instances_val2017.json"))
        print("Đã giải nén", ANN.name)
    coco = json.loads(ANN.read_text(encoding="utf-8"))
    licenses = {l["id"]: l for l in coco["licenses"]}

    # 2. Chia dev / pool theo image_id
    images = sorted(coco["images"], key=lambda im: im["id"])
    dev, pool = images[:n_dev], images[n_dev:n_dev + n_pool]
    print(f"Chia: {len(dev)} dev (id {dev[0]['id']}–{dev[-1]['id']}), "
          f"{len(pool)} pool (id {pool[0]['id']}–{pool[-1]['id']})")

    # 3. Tải ảnh
    todo = [im for im in dev + pool if not (IMG / im["file_name"]).exists()]
    print(f"Tải {len(todo)} ảnh (đã có {len(dev) + len(pool) - len(todo)})...")

    def fetch(im):
        try:
            download(IMG_URL.format(im["file_name"]), IMG / im["file_name"])
            return None
        except Exception as e:  # noqa: BLE001
            return f"{im['file_name']}: {e}"

    errors = []
    with ThreadPoolExecutor(16) as ex:
        for i, err in enumerate(ex.map(fetch, todo), 1):
            if err:
                errors.append(err)
            if i % 100 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}", end="\r")
    print()
    if errors:
        print(f"{len(errors)} ảnh lỗi, chạy lại lệnh để tải bù:")
        for e in errors[:10]:
            print("  ", e)
        sys.exit(1)

    # 4. Ghi split (không chứa nhãn người)
    def info(im):
        lic = licenses[im["license"]]
        return {
            "image_id": im["id"], "file": im["file_name"],
            "width": im["width"], "height": im["height"],
            "license": lic["name"], "license_url": lic["url"],
            "flickr_url": im.get("flickr_url", ""),
            "sha256": hashlib.sha256((IMG / im["file_name"]).read_bytes()).hexdigest(),
        }

    split = {
        "source": "COCO 2017 val2017 (https://cocodataset.org)",
        "access_date": date.today().isoformat(),
        "rule": f"Sắp theo image_id; {len(dev)} ảnh đầu = dev, {len(pool)} ảnh kế tiếp = pool",
        "dev": [info(im) for im in dev],
        "pool": [info(im) for im in pool],
    }
    out = DATA / ("split_test.json" if args.test else "split.json")
    out.write_text(json.dumps(split, indent=1, ensure_ascii=False), encoding="utf-8")

    lic_count = {}
    for it in split["pool"]:
        lic_count[it["license"]] = lic_count.get(it["license"], 0) + 1
    print(f"Đã ghi {out.relative_to(ROOT)}: {len(split['dev'])} dev, {len(split['pool'])} pool")
    print("Giấy phép trong pool:")
    for k, v in sorted(lic_count.items(), key=lambda x: -x[1]):
        print(f"  {v:5d}  {k}")


if __name__ == "__main__":
    main()

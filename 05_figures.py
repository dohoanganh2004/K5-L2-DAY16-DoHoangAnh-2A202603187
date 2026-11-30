"""Bước 5 · Vẽ hình minh hoạ ca đúng / sai cho báo cáo.

Đọc data/verify_details.json (do 04_verify.py tạo), evidence/selected.csv (lấy method/rank)
và ảnh trong data/val2017/. Mỗi hình gồm ảnh gốc + một ô phóng to vùng có người nhỏ.

  xanh lá          small_gt              người nhỏ trong nhãn
  đỏ               valid_preds           dự đoán hợp lệ (conf >= 0.30)
  vàng, viền dày   missed_gt             người nhỏ bị bỏ sót
  cam, nét đứt     low_conf_small_preds  box nhỏ tin cậy thấp

Từ chối vẽ ảnh có giấy phép "NoDerivs" (không được tạo tác phẩm phái sinh).
Lưu evidence/figures/<sample_id>.png.

Chạy:  python 05_figures.py                       (4 ảnh mặc định)
       python 05_figures.py coco-000000284725 ... (ảnh tuỳ chọn)
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
IMG = DATA / "val2017"
OUT = ROOT / "evidence" / "figures"
DEFAULT = ["coco-000000284725", "coco-000000151480", "coco-000000163057", "coco-000000231508"]

# (khoá, màu, độ dày, kiểu nét, nhãn chú giải) — vẽ theo thứ tự này, missed_gt nằm trên cùng
LAYERS = [
    ("small_gt", "#22c55e", 1.4, "-", "người nhỏ (nhãn)"),
    ("valid_preds", "#ef4444", 1.2, "-", "dự đoán conf ≥ 0.30"),
    ("low_conf_small_preds", "#f97316", 1.2, "--", "box nhỏ conf thấp"),
    ("missed_gt", "#facc15", 3.0, "-", "người nhỏ bị bỏ sót"),
]


def load_ranks():
    ranks = {}
    with open(ROOT / "evidence" / "selected.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ranks.setdefault(row["sample_id"], []).append(f"{row['method']} #{row['rank']}")
    return ranks


def zoom_window(d):
    """Ô vuông chứa nhiều box mục tiêu nhất; ưu tiên missed_gt > small_gt > box conf thấp."""
    W, H = d["width"], d["height"]
    anchors = d["missed_gt"] or d["small_gt"] or d["low_conf_small_preds"] or d["valid_preds"]
    if not anchors:
        return 0, 0, W, H
    hs = sorted(b[3] - b[1] for b in anchors)
    side = min(max(6 * hs[len(hs) // 2], 96), 0.6 * min(W, H))

    def window(b):
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        x0 = min(max(cx - side / 2, 0), W - side)
        y0 = min(max(cy - side / 2, 0), H - side)
        return x0, y0, x0 + side, y0 + side

    def count(win):
        return sum(win[0] <= b[0] and b[2] <= win[2] and win[1] <= b[1] and b[3] <= win[3]
                   for b in anchors)

    return max((window(b) for b in anchors), key=count)


def draw_boxes(ax, d, lw_scale=1.0):
    for key, color, lw, ls, _ in LAYERS:
        for b in d[key]:
            ax.add_patch(mpatches.Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1],
                                            fill=False, edgecolor=color, linewidth=lw * lw_scale,
                                            linestyle=ls))


def render(d, ranks):
    sid = d["sample_id"]
    if "noderivs" in d["license"].lower().replace("-", "").replace(" ", ""):
        print(f"  BỎ QUA {sid}: giấy phép '{d['license']}' không cho phép sửa ảnh")
        return None

    img = Image.open(IMG / d["file"]).convert("RGB")
    W, H = img.size
    x0, y0, x1, y1 = zoom_window(d)

    fig, (ax_full, ax_zoom) = plt.subplots(
        1, 2, figsize=(12, 6.2), gridspec_kw={"width_ratios": [W / H, 1]})

    ax_full.imshow(img)
    draw_boxes(ax_full, d)
    ax_full.add_patch(mpatches.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                                         edgecolor="white", linewidth=1.5, linestyle=":"))
    ax_full.set_title("Ảnh gốc (khung trắng chấm = vùng phóng to)", fontsize=10)

    ax_zoom.imshow(img)
    draw_boxes(ax_zoom, d, lw_scale=1.6)
    ax_zoom.set_xlim(x0, x1)
    ax_zoom.set_ylim(y1, y0)
    ax_zoom.set_title(f"Phóng to ×{W / (x1 - x0):.1f}", fontsize=10)
    for ax in (ax_full, ax_zoom):
        ax.set_xticks([])
        ax.set_yticks([])

    where = ", ".join(ranks.get(sid, d["methods"]))
    verdict = "ĐÚNG (có người nhỏ bị bỏ sót)" if d["verified"] else "SAI (không có ca bỏ sót)"
    fig.suptitle(f"{sid}  ·  {where}  ·  verified={str(d['verified']).lower()} — {verdict}\n"
                 f"{len(d['small_gt'])} người nhỏ / {len(d['missed_gt'])} bị bỏ sót",
                 fontsize=12)
    handles = [mpatches.Patch(facecolor="none", edgecolor=c, linewidth=lw, linestyle=ls, label=lab)
               for _, c, lw, ls, lab in LAYERS]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=9, frameon=False,
               bbox_to_anchor=(0.5, 0.045))
    fig.text(0.5, 0.012,
             f"Ảnh: {d['flickr_url']}, {d['license']} · COCO 2017 val2017 · đã vẽ thêm khung",
             ha="center", fontsize=8, color="#444")
    fig.tight_layout(rect=(0, 0.08, 1, 0.93))

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{sid}.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def main():
    details = json.loads((DATA / "verify_details.json").read_text(encoding="utf-8"))
    ranks = load_ranks()
    ids = sys.argv[1:] or DEFAULT
    for sid in ids:
        if sid not in details:
            print(f"  KHÔNG CÓ {sid} trong verify_details.json")
            continue
        path = render(details[sid], ranks)
        if path:
            print(f"  {sid} → {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

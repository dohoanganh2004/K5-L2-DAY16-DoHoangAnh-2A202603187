# Day 16 · Đề A · Tìm thêm ảnh có người nhỏ bị bỏ sót

Tìm thêm ảnh chứa người nhỏ mà mô hình đã bỏ sót. So sánh cách tìm của nhóm với chọn ngẫu nhiên. Đây là bài làm theo nhóm.

## Khung báo cáo nộp bài

### Vấn đề và nghiên cứu

- **Phạm vi:** Trên bộ dữ liệu **COCO 2017 (`val2017`)**, tìm thêm các ảnh trong kho ứng viên (`pool`) có ít nhất một người kích thước nhỏ (`category_id = 1`, `iscrowd = 0`, chiều cao khung bao `< 32 px`) bị mô hình phát hiện đối tượng **YOLOv8n** (`yolov8n.pt`) bỏ sót ở ngưỡng tin cậy `conf = 0,30` và ngưỡng khớp `IoU = 0,50`.
- **Giả thuyết:** Khi chạy detector ở ngưỡng chuẩn `0,30`, các đối tượng người nhỏ ở xa thường vẫn tạo ra phản hồi yếu nhưng bị loại do điểm tin cậy rơi vào vùng dưới ngưỡng. Vì vậy, **sự xuất hiện của các box `person` nhỏ (`cao < 32 px`) có độ tin cậy `0,05 ≤ conf < 0,30` báo hiệu ảnh có người nhỏ bị bỏ sót**.
- **Tài liệu kỹ thuật tham khảo:**
  1. Tsung-Yi Lin et al., *"Microsoft COCO: Common Objects in Context"* (ECCV 2014, [arXiv:1405.0312](https://arxiv.org/abs/1405.0312)) — định nghĩa nhóm vật thể nhỏ (*small objects* có diện tích `< 32² px`) và giao thức đánh giá khớp khung bao theo IoU. Nhóm điều chỉnh thành **chiều cao `< 32 px`** vì người là vật thể dáng đứng: chiều cao phản ánh khoảng cách tốt hơn diện tích.
  2. Ultralytics, *"YOLOv8 Documentation"* ([docs.ultralytics.com/models/yolov8](https://docs.ultralytics.com/models/yolov8/)) — cơ chế suy luận, lọc ngưỡng `conf` và quy chiếu tọa độ `xyxy` về kích thước ảnh gốc.
- **Lý do chọn phương pháp:** Hoàn toàn **không cần nhãn của kho `pool`** trước khi khoá danh sách và **chỉ cần 1 lần chạy detector duy nhất** (`conf = 0,05`) cho cả việc xếp hạng chọn mẫu lẫn bước chấm điểm ở ngưỡng `0,30`. Kết quả trên tập `dev` (500 ảnh, chạy cùng bước chấm điểm sau khi đã khoá danh sách) cũng ủng hộ tín hiệu này: nhóm ảnh có `score proposed > 0` có tỷ lệ bỏ sót **53,57%** (`45/84`), cao gấp hơn 13 lần nhóm `score = 0` (**4,09%**, `17/416`). Các ngưỡng của proposed (`h < 32 px`, `0,05 ≤ conf < 0,30`) được chọn từ trước theo định nghĩa lỗi mục tiêu, không tinh chỉnh dựa trên kết quả dev.

### Dữ liệu và quyền sử dụng

- **Nguồn dữ liệu & cách chia tập:**
  - Nguồn: **COCO 2017 `val2017`** (`https://cocodataset.org`, ngày truy cập `2026-11-30` ghi trong [`data/split.json`](data/split.json)).
  - Quy tắc chia tất định theo `image_id` tăng dần được chốt trước mọi bước chạy mô hình:
    - **Tập `dev`:** `500` ảnh đầu (`image_id` `139–56545`), dùng để kiểm chứng tín hiệu đề xuất.
    - **Tập `pool`:** `2.000` ảnh kế tiếp (`image_id` `57027–289586`), dùng làm kho ứng viên; `data/split.json` không chứa nhãn người để tránh rò rỉ nhãn trước khi khoá danh sách.
- **Quyền sử dụng dữ liệu, nhãn & mô hình:**
  - **Ảnh gốc:** Các ảnh từ Flickr thuộc COCO `val2017` dưới giấy phép Creative Commons / kho công cộng. Thống kê giấy phép trong `2.000` ảnh `pool`: `600` Attribution-NonCommercial-ShareAlike (`BY-NC-SA`), `531` Attribution-NonCommercial-NoDerivs (`BY-NC-ND`), `354` Attribution (`BY`), `248` Attribution-NonCommercial (`BY-NC`), `166` Attribution-ShareAlike (`BY-SA`), `99` Attribution-NoDerivs (`BY-ND`), và `2` No known copyright restrictions. Chi tiết nguồn, giấy phép và mã băm `sha256` của toàn bộ 97 ảnh được chọn nằm trong [`data_manifest.csv`](data_manifest.csv).
  - **Nhãn gốc COCO (`instances_val2017.json`):** Giấy phép **CC BY 4.0**.
  - **Mô hình `YOLOv8n` (`yolov8n.pt`):** Giấy phép **AGPL-3.0** (Ultralytics), sử dụng cho mục đích học tập (`approved_use = lab`). Trọng số `yolov8n.pt` được huấn luyện trên `COCO train2017`, tách biệt hoàn toàn với tập `val2017` dùng làm `dev` và `pool`.
- **Giới hạn & bảo vệ bản quyền:**
  - Các ảnh trong COCO `val2017` là ảnh chụp độc lập nên mỗi ảnh được coi là **1 cảnh riêng** (`group_id = coco-scene-<image_id>`).
  - Các ảnh mang điều khoản **`NoDerivs`** (`BY-NC-ND`, `BY-ND`) **không được vẽ đè khung bao** lên ảnh minh hoạ (tránh tạo tác phẩm phái sinh).
  - Repo **không chứa ảnh gốc** (`data/val2017/` được loại trừ qua `.gitignore`); người chấm có thể tải lại đúng ảnh bằng `01_prepare.py` và đối chiếu `checksum` (`sha256`) trong `data_manifest.csv`.

### Cài đặt và chạy lại

**Môi trường đã chạy:** Windows, Python 3.11.9, GPU NVIDIA GeForce RTX 3050 Laptop 4 GB, PyTorch bản CUDA 12.8.
Thư viện chính: `torch 2.11.0+cu128`, `torchvision 0.26.0+cu128`, `ultralytics 8.4.222`, `numpy 2.4.6`, `pandas 3.1.1`, `pillow 13.0.0`, `matplotlib 3.11.2`. Danh sách đầy đủ có trong `requirements.txt` (sinh bằng `pip freeze`).

**Cài đặt**
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1            # macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu128
```
Máy không có GPU NVIDIA: cài `torch` và `torchvision` bản CPU trước, rồi cài phần còn lại. `02_detect.py` tự chuyển sang CPU nhưng chạy chậm hơn.

**Thứ tự chạy**

| Bước | Lệnh | Đầu ra | Ghi chú |
|---|---|---|---|
| 1 | `python 01_prepare.py` | `data/val2017/` (không commit), `data/split.json` | Tải nhãn và 2500 ảnh COCO val2017; chia 500 dev / 2000 pool theo `image_id`. Thử nhanh: `--test` |
| 2 | `python 02_detect.py` | `data/preds.json` | YOLOv8n (`yolov8n.pt`, tự tải), `conf=0.05`, chỉ lớp person, ảnh 640. Thử nhanh: `--limit 20` |
| 3 | `python 03_select.py` | `evidence/selected.csv` (`verified` trống) | Chỉ đọc `split.json` + `preds.json`, không đọc nhãn. Baseline seed 42, proposed top-50 |
| — | commit **"Khoa danh sach"** | | Khoá hai danh sách trước khi mở nhãn pool |
| 4 | `python 04_verify.py` | điền `verified`, `data/verify_details.json` | Người nhỏ: h < 32 px, bỏ `iscrowd=1`; hợp lệ: conf ≥ 0,30; khớp: IoU ≥ 0,50 |
| 5 | `python 05_figures.py` | `evidence/figures/*.png` | Chỉ vẽ ảnh không có giấy phép NoDerivs |
| 6 | `python 06_manifest.py` | `data_manifest.csv` | Mỗi ảnh trong `selected.csv` một dòng |

**Cấu hình** nằm ở đầu từng file: `K = 50`, `SEED = 42`, `MAX_H = 32`, khoảng conf của proposed `0.05–0.30`, ngưỡng xác minh conf `0.30` và IoU `0.50`.

**Bước chạy lại khi demo:** `python 03_select.py`. Bước này tất định (seed cố định, dữ liệu vào là `split.json` và `preds.json` đã commit) nên tạo lại đúng hai danh sách trong `evidence/selected.csv`; kiểm bằng `git diff evidence/selected.csv` (chỉ khác cột `verified` đang để trống). Chạy tiếp `python 04_verify.py` để ra lại bảng 6/50 và 46/50.

### Đối chứng và kết quả

- **Điều kiện so sánh & chống rò rỉ nhãn:**
  - **Đơn vị đếm:** Ảnh (`evaluation_unit = image`), cùng chọn **`K = 50` ảnh** từ kho `pool` (`2.000` ảnh).
  - **Đối chứng (`baseline`):** Lấy mẫu ngẫu nhiên tất định `random.Random(42).sample(pool, 50)`.
  - **Đề xuất (`proposed`):** Xếp hạng ảnh `pool` giảm dần theo số box `person` cao `< 32 px` có `0,05 ≤ conf < 0,30` (nếu hoà thì xếp theo tổng `conf`), lấy top `50`.
  - Danh sách ứng viên của cả hai cách được chốt và đẩy lên Git tại commit `"Khoa danh sach"` (`b98c79e`) **trước** khi mở nhãn `pool` để chấm điểm tại commit `3518224`.
  - Hai danh sách có **97 ảnh duy nhất** và **3 ảnh trùng** (`coco-000000207844`, `coco-000000231508`, `coco-000000210394`), cả 3 ảnh trùng đều dùng chung một kết quả xác minh (`verified = true`).
- **Kết quả kiểm chứng trên tập `dev` (`500` ảnh, `python 04_verify.py --split dev`):**
  - Toàn bộ `dev`: `62/500` (**12,40%**) ảnh có ít nhất 1 người nhỏ bị bỏ sót.
  - Nhóm có tín hiệu `score proposed > 0`: **`45/84` (53,57%)** so với nhóm `score = 0`: **`17/416` (4,09%)** → chênh lệch **`+49,48` điểm phần trăm**.
- **Bảng kết quả chính thức trên kho `pool` (`K = 50`):**

| Phương pháp | Số ảnh có lỗi mục tiêu (Tử số / Mẫu số) | Tỷ lệ (%) | Chênh lệch (`proposed − baseline`) | Bằng chứng |
| --- | --- | --- | --- | --- |
| `baseline` (chọn ngẫu nhiên, `seed = 42`) | **6 / 50** | **12,00%** | — | [`evidence/selected.csv`](evidence/selected.csv) |
| `proposed` (top-50 theo số box nhỏ `0,05 ≤ conf < 0,30`) | **46 / 50** | **92,00%** | **`+80,00` điểm phần trăm** | [`evidence/selected.csv`](evidence/selected.csv) |

- **Đường dẫn bằng chứng & hình minh hoạ (chỉ vẽ trên ảnh không có `NoDerivs`):**
  - Bảng kết quả xác minh: [`evidence/selected.csv`](evidence/selected.csv)
  - Bảng kê nguồn & giấy phép (97 mẫu): [`data_manifest.csv`](data_manifest.csv)
  - Hình minh hoạ trong `evidence/figures/` (ví dụ: [`coco-000000284725.png`](evidence/figures/coco-000000284725.png), [`coco-000000163057.png`](evidence/figures/coco-000000163057.png), [`coco-000000151480.png`](evidence/figures/coco-000000151480.png) và các tệp `evidence/figures/*.png` đi kèm).

### Phân tích lỗi và bước tiếp theo

**Các ca sai của proposed (4/50).** Không có ảnh nào trong 4 ảnh này có người nhỏ bị bỏ sót, nhưng nguyên nhân khác nhau:

| Hạng | Ảnh | Người nhỏ (nhãn) | Bị bỏ sót | Box nhỏ tin cậy thấp | Nguyên nhân |
|---|---|---|---|---|---|
| #2 | coco-000000163057 | 3 | 0 | 29 | YOLO bắt được cả 3 người nhỏ có nhãn. Nhiều box cam là người rất xa không có nhãn; một số là đồ vật bị nhận nhầm thành người: **thùng rác** (box cam đứng giữa ô phóng to) và túi đồ trên cỏ |
| #18 | coco-000000060886 | 2 | 0 | 14 | Có người nhỏ nhưng YOLO đều bắt được |
| #21 | coco-000000057672 | 1 | 0 | 13 | Có người nhỏ nhưng YOLO đều bắt được |
| #32 | coco-000000151480 | 0 | 0 | 11 | Cả 11 box cam là **khán giả thật** sau lan can (chỉ lộ đầu, vai), nhưng nhãn COCO không có người nhỏ nào ([hình](evidence/figures/coco-000000151480.png)) |

**Ca sai #32: giới hạn của nhãn, không phải của phương pháp.** Tín hiệu proposed tìm đúng người nhỏ mà YOLO không tự tin. Nhưng khán đài không được gán nhãn từng người: có thể COCO gộp thành vùng `iscrowd=1`, vốn bị bỏ qua khi chấm, hoặc không gán nhãn. Vì vậy ảnh bị tính sai. Tương tự, ở ảnh #2 nhiều người ở xa cuối bãi cỏ cũng không có nhãn ([hình](evidence/figures/coco-000000163057.png)). Do đó tỷ lệ 46/50 của proposed có thể **thấp hơn thực tế**. Baseline cũng chịu cùng giới hạn nhãn, nhưng nhóm chưa kiểm tay để đo mức ảnh hưởng lên mỗi cách.

**Tín hiệu proposed bị nhiễu bởi vật giống đầu người.** Ở ảnh coco-000000284725 (proposed #12, đúng, [hình](evidence/figures/coco-000000284725.png)), phần lớn box cam là **tựa ghế sau cửa kính xe buýt** và một box trên cửa kính ô tô. Ảnh vẫn được tính đúng vì có 5 người đi bộ nhỏ phía sau xe bị bỏ sót thật. Ảnh coco-000000163057 (#2) cho thấy lỗi tương tự ngoài trời: **thùng rác** có dáng đứng, cao và tối màu giống người ở xa nên YOLO cho một box person tin cậy thấp. Như vậy số box tin cậy thấp đo được "YOLO đang lưỡng lự", chứ không phải lúc nào cũng là "có người": proposed có thể chọn đúng ảnh nhưng vì lý do sai.

**Giới hạn của định nghĩa lỗi mục tiêu.** Nhãn COCO gán cả **hành khách ngồi trong xe** (ảnh #12 có một người nhỏ bị bỏ sót sau cửa kính xe buýt). Theo `target_failure`, đây vẫn là ca bỏ sót hợp lệ, nhưng với bài toán người đi bộ thì loại này ít quan trọng. Ngoài ra:
- K = 50 nên mỗi ảnh tương đương 2 điểm phần trăm.
- Chỉ thử một detector (YOLOv8n, imgsz 640) và một bộ ngưỡng (conf 0,30, IoU 0,50).
- Người nhỏ được định nghĩa theo chiều cao pixel của ảnh gốc, không theo khoảng cách thật.

**Bước tiếp theo**
1. **Kiểm tay box cam** trong 4 ca sai và một mẫu ca đúng, đếm tỉ lệ box là người thật, người thật không có nhãn, và đồ vật, để đo mức nhiễu của tín hiệu.
2. **Lọc box nằm trong xe:** bỏ box person tin cậy thấp nằm hoàn toàn trong box car/bus/truck mà YOLO phát hiện. Áp dụng tương tự cho định nghĩa lỗi nếu chỉ quan tâm người đi bộ.
3. **Tách thống kê `iscrowd`:** báo riêng số ảnh được chọn có vùng `iscrowd=1`, để biết bao nhiêu ca "sai" là do nhãn.
4. **Thử biến thể của detector:** chạy YOLO với `imgsz=1280` hoặc YOLOv8s để xem số người nhỏ bị bỏ sót giảm bao nhiêu. Tín hiệu proposed vẫn dùng được để tìm ca khó cho mô hình mới.
5. **Tăng cỡ mẫu:** tăng K hoặc mở rộng kho (ví dụ toàn bộ 5000 ảnh val2017) để thu hẹp sai số, vì với K = 50 mỗi ảnh tương đương 2 điểm phần trăm. Có thể kiểm thêm độ ổn định của baseline bằng nhiều seed khác nhau.

### Demo và đóng góp

- **Phân công đóng góp (Nhóm `2A202603187`):**
  - **Người 1 (`Đỗ Hoàng Anh`):** Thực hiện `01_prepare.py` (chia `dev`/`pool`, tải dữ liệu), `02_detect.py` (chạy `YOLOv8n`), `03_select.py` và commit khoá danh sách (`"Khoa danh sach"`), `05_figures.py` (xuất ảnh minh hoạ trong `evidence/figures/`), viết mục *Phân tích lỗi và bước tiếp theo* và *Cài đặt và chạy lại*.
  - **Người 2 (`Bùi Văn Thắng`):** Thực hiện `04_verify.py` (ghép tham lam 1-1 theo IoU, chấm điểm trên `dev` và `pool`, điền `evidence/selected.csv`), `06_manifest.py` (lập `data_manifest.csv` cho 97 mẫu), hoàn thiện các mục báo cáo còn lại trong `README.md` và cập nhật `submission.json`.
- **Bước chạy lại khi demo & giải thích ca sai:**
  - Chạy trực tiếp `python 03_select.py` (tất định, tái tạo chính xác danh sách `baseline` và `proposed` từ `data/split.json` + `data/preds.json` mà không chạm nhãn) và `python 04_verify.py` để kiểm chứng lại kết quả `6/50` vs `46/50` (`+80,00` điểm phần trăm).
  - Mở hình minh hoạ ca sai [`evidence/figures/coco-000000163057.png`](evidence/figures/coco-000000163057.png) (`proposed` hạng #2, `verified = false`): giải thích vì sao ảnh có tới 29 box nhỏ tin cậy thấp nhưng không có ca bỏ sót nào (cả 3 người nhỏ có nhãn đơn lẻ đều đã được YOLO bắt trúng, trong khi các box tin cậy thấp còn lại rơi vào những người ở quá xa không có nhãn COCO hoặc đồ vật trên bãi cỏ như thùng rác bị nhận nhầm là người).

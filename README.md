# Day 16 · Đề A · Tìm thêm ảnh có người nhỏ bị bỏ sót

Tìm thêm ảnh chứa người nhỏ mà mô hình đã bỏ sót. So sánh cách tìm của nhóm với chọn ngẫu nhiên. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề A. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Trong `protocol.target_failure`, định nghĩa người nhỏ và thế nào là một ca bỏ sót. Nếu dùng mô hình phát hiện, ghi phiên bản, ngưỡng tin cậy và ngưỡng IoU (độ chồng giữa hai khung bao) dùng để xác minh.
- Chọn cùng `K` ảnh từ cùng kho ứng viên cho hai cách. Dùng chọn ngẫu nhiên làm đối chứng. Tách tập dùng để phát triển phương pháp khỏi kho ứng viên. Nếu giả lập kho chưa gán nhãn, chỉ mở nhãn sau khi đã chốt danh sách.
- Điền `evidence/selected.csv`. Đặt `method=baseline` cho chọn ngẫu nhiên và `method=proposed` cho cách của nhóm. Đánh `rank` từ 1 đến `K` riêng cho mỗi cách. `verified=true` khi ảnh có lỗi mục tiêu đã xác minh, `false` khi đã kiểm và ảnh không có lỗi đó.
- Báo tỷ lệ ảnh có lỗi mục tiêu cho từng cách và mức chênh theo điểm phần trăm. Nếu đối chứng bằng 0, chỉ báo chênh lệch. Minh họa ít nhất **3 ảnh** đúng hoặc sai bằng tư liệu được phép chia sẻ.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "A",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "image",
    "baseline": {
      "name": "Lấy mẫu ngẫu nhiên",
      "seed": 16
    },
    "proposed": {
      "name": "Tìm ảnh tương tự",
      "seed": null
    },
    "split_rule": "Tách tập dev khỏi kho ứng viên theo cảnh.",
    "verification_rule": "Đối chiếu nhãn gốc và dự đoán sau khi khóa danh sách. Ngưỡng tin cậy 0,30 và IoU 0,50.",
    "k": 2,
    "target_failure": "Ảnh có ít nhất một người cao dưới 32 px mà detector bỏ sót."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,img-02,false,README.md
baseline,2,img-03,false,README.md
proposed,1,img-01,true,README.md
proposed,2,img-02,false,README.md
```

Kết quả ví dụ: đối chứng 0/2, cách của nhóm 1/2, chênh lệch **+50 điểm phần trăm**.

## Khung báo cáo nộp bài

Điền nội dung thật dưới từng mục sau.

### Vấn đề và nghiên cứu

[Nêu phạm vi, giả thuyết, ít nhất một tài liệu kỹ thuật đáng tin cậy đã đọc và lý do chọn phương pháp.]

### Dữ liệu và quyền sử dụng

[Nêu lý do chọn dữ liệu, cách chia tập, số mẫu hoặc số cảnh và những giới hạn. Ghi quyền của dữ liệu, nhãn và mô hình nếu dùng. Nếu tự thu dữ liệu, mô tả cách xin đồng ý, bảo vệ người tham gia và giới hạn quyền xem. Ghi rõ nguồn nếu dùng dữ liệu diễn cảnh hoặc mô phỏng.]

### Cài đặt và chạy lại

[Ghi phiên bản thư viện, lệnh hoặc thứ tự ô notebook, cấu hình và một bước có thể chạy lại khi demo.]

### Đối chứng và kết quả

[Nêu đối chứng, điều kiện so sánh, bảng kết quả, đơn vị đếm và đường dẫn tới bằng chứng. Ghi tử số và mẫu số với các tỷ lệ.]

### Phân tích lỗi và bước tiếp theo

**Các ca sai của proposed (4/50).** Không có ảnh nào trong 4 ảnh này có người nhỏ bị bỏ sót, nhưng nguyên nhân khác nhau:

| Hạng | Ảnh | Người nhỏ (nhãn) | Bị bỏ sót | Box nhỏ tin cậy thấp | Nguyên nhân |
|---|---|---|---|---|---|
| #2 | coco-000000163057 | 3 | 0 | 29 | YOLO bắt được cả 3 người nhỏ có nhãn. Nhiều box cam là người rất xa không có nhãn, một số là đồ vật trên cỏ |
| #18 | coco-000000060886 | 2 | 0 | 14 | Có người nhỏ nhưng YOLO đều bắt được |
| #21 | coco-000000057672 | 1 | 0 | 13 | Có người nhỏ nhưng YOLO đều bắt được |
| #32 | coco-000000151480 | 0 | 0 | 11 | Cả 11 box cam là **khán giả thật** sau lan can (chỉ lộ đầu, vai), nhưng nhãn COCO không có người nhỏ nào ([hình](evidence/figures/coco-000000151480.png)) |

**Ca sai #32: giới hạn của nhãn, không phải của phương pháp.** Tín hiệu proposed tìm đúng người nhỏ mà YOLO không tự tin. Nhưng khán đài không được gán nhãn từng người: có thể COCO gộp thành vùng `iscrowd=1`, vốn bị bỏ qua khi chấm, hoặc không gán nhãn. Vì vậy ảnh bị tính sai. Tương tự, ở ảnh #2 nhiều người ở xa cuối bãi cỏ cũng không có nhãn ([hình](evidence/figures/coco-000000163057.png)). Do đó precision 46/50 có thể **thấp hơn thực tế**, trong khi baseline gần như không bị ảnh hưởng vì ít chọn trúng ảnh đông người ở xa.

**Tín hiệu proposed bị nhiễu bởi vật giống đầu người.** Ở ảnh coco-000000284725 (proposed #12, đúng, [hình](evidence/figures/coco-000000284725.png)), phần lớn box cam là **tựa ghế sau cửa kính xe buýt** và một box trên cửa kính ô tô. Ảnh vẫn được tính đúng vì có 5 người đi bộ nhỏ phía sau xe bị bỏ sót thật. Như vậy số box tin cậy thấp đo được "YOLO đang lưỡng lự", chứ không phải lúc nào cũng là "có người": proposed có thể chọn đúng ảnh nhưng vì lý do sai.

**Giới hạn của định nghĩa lỗi mục tiêu.** Nhãn COCO gán cả **hành khách ngồi trong xe** (ảnh #12 có một người nhỏ bị bỏ sót sau cửa kính xe buýt). Theo `target_failure`, đây vẫn là ca bỏ sót hợp lệ, nhưng với bài toán người đi bộ thì loại này ít quan trọng. Ngoài ra:
- K = 50 nên mỗi ảnh tương đương 2 điểm phần trăm.
- Chỉ thử một detector (YOLOv8n, imgsz 640) và một bộ ngưỡng (conf 0,30, IoU 0,50).
- Người nhỏ được định nghĩa theo chiều cao pixel của ảnh gốc, không theo khoảng cách thật.

**Bước tiếp theo**
1. **Kiểm tay box cam** trong 4 ca sai và một mẫu ca đúng, đếm tỉ lệ box là người thật, người thật không có nhãn, và đồ vật, để đo mức nhiễu của tín hiệu.
2. **Lọc box nằm trong xe:** bỏ box person tin cậy thấp nằm hoàn toàn trong box car/bus/truck mà YOLO phát hiện. Áp dụng tương tự cho định nghĩa lỗi nếu chỉ quan tâm người đi bộ.
3. **Tách thống kê `iscrowd`:** báo riêng số ảnh được chọn có vùng `iscrowd=1`, để biết bao nhiêu ca "sai" là do nhãn.
4. **Thử biến thể của detector:** chạy YOLO với `imgsz=1280` hoặc YOLOv8s để xem số người nhỏ bị bỏ sót giảm bao nhiêu. Tín hiệu proposed vẫn dùng được để tìm ca khó cho mô hình mới.
5. **Kiểm chứng trên dev:** so tỉ lệ ảnh có người nhỏ bị bỏ sót giữa nhóm ảnh có score > 0 và score = 0 (`python 04_verify.py --split dev`).

### Demo và đóng góp

[Ghi mỗi thành viên làm gì, bước đã demo và lời giải thích một ca sai. Nếu có thử thách bổ sung, dẫn tới phần minh chứng.]

# Chấm lượt train dunsany-qwen3-14b (2026-12-22)

Máy A100 40 GB, 4-bit. Loss trên tập val: 2,091 → 2,075 (giữ) → 2,078.

| | Dunsany | Morris | Cabell | Pyle | Từ giữa câu (trung vị) |
|---|---|---|---|---|---|
| Văn thật, sách để dành | 0,467 | 0,809 | 0,924 | 0,809 | 31 |
| Trước khi train | 0,700 | 0,823 | 0,790 | 0,753 | 17 |
| Sau khi train (bản nháp 0) | 0,468 | 0,775 | 0,915 | 0,847 | 22,5 |

Delta, càng thấp càng gần. Năm bản nháp: 0,453 đến 0,480. Không chép cụm 8 từ nào từ văn đã học. Không bản nào cụt giữa câu (50 bản).
Độ dài: khoảng 85% số từ thẻ yêu cầu.

Đọc tay 10 bản nháp 0: hầu hết sự kiện của thẻ đều có mặt, nhưng khoảng một nửa có chỗ tự mâu thuẫn (ví dụ 7267-1: sông sâu tới gối rồi lặn sáu mét; 7273-1: cửa sổ không mở được vì đang hé).

Giới hạn: thẻ để dành được viết từ chính sách của Dunsany nên có sẵn chữ và tên của ông (bản trước khi train cũng nhận đúng thẻ ấy). Chưa thử với thẻ của thế giới tự dựng.

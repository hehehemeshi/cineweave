# Dunsany vòng 2 (đoạn ngắn) so với vòng 1 (2026-12-22)

L4, 4-bit. Loss kiểm tra: vòng 1 là 2,281; vòng 2 sau lượt 1 là **2,226 (giữ)**, sau lượt 2 là 2,246 (bắt đầu học vẹt).
Hai bản viết cùng 41 thẻ, 3 bản nháp mỗi thẻ. 38 thẻ ngắn được chấm mù, 2 nháp mỗi thẻ mỗi bản (76 đoạn mỗi bên),
hai người chấm là model, mỗi thẻ chỉ một người chấm.

| | Vòng 1 | Vòng 2 |
|---|---|---|
| Đoạn không lỗi nào | 9/76 | **22/76** |
| Dùng được ngay (đủ việc, không lỗi, không viết lố) | 8/76 | **17/76** |
| Dùng được, riêng 3 cảnh mới | 0/18 | **6/18** |
| Viết lố sang việc ngoài thẻ | 13/76 | **2/76** |
| Mức kể đủ việc | **0,92** | 0,88 |
| Độ dài so với thẻ: cảnh mới / sách để riêng | **0,97** / 1,05 | 0,59 / 0,88 |
| Cụm 5 từ chép từ thẻ, mỗi đoạn (cảnh mới / sách để riêng) | 7,5 / 5,5 | **3,6 / 1,8** |
| Điểm văn 1-5 | 2,75 | 2,67 (không khác biệt rõ) |
| Delta, sách để riêng (văn thật 0,551) | **0,52-0,56** | 0,58-0,60 |
| Lỗi trên 1.000 từ | 7,3 | 7,7 |

- Khác biệt vượt mức ngẫu nhiên (bootstrap theo thẻ, 95%): không lỗi +0,17 [0,07; 0,28]; dùng được +0,12 [0,01; 0,24];
  viết lố -0,14 [-0,26; -0,04]; kể đủ việc -0,05 [-0,09; -0,01].
- Lỗi tính theo số từ KHÔNG giảm: vòng 2 sạch hơn một phần vì viết ngắn hơn.
- Mục tiêu độ dài không đạt: chính vòng 1 đã viết đúng độ dài khi nhận thẻ ngắn 2-3 việc.
  Cách chia thẻ ngắn giúp độ dài, không phải việc train thêm.
- Không bản nào chép cụm 8 từ từ văn Dunsany. Mọi đoạn đều tự dừng.
- Chọn 1 trong 2 nháp: vòng 1 có 8/38 thẻ có đoạn dùng được, vòng 2 có 14/38, gộp cả hai bản 17/38.
- Pipeline đã đổi sang vòng 2 (`dunsany`); vòng 1 còn ở `dunsany-v1`.

## Thử bước soát lỗi (thư mục `soat/`)

Trên 38 thẻ, mỗi thẻ 4 nháp (2 của vòng 1, 2 của vòng 2). Người chọn, người sửa và người chấm là các model khác lượt, người chấm không biết bản nào đã sửa.

| | Dùng được | Lỗi mỗi đoạn |
|---|---|---|
| Lấy đại một nháp | 6/38 | 1,30 |
| Code tự chấm điểm chọn | 4/38 | 1,37 |
| Đọc soát rồi chọn (cùng thang chấm trên) | 13/38 | 0,76 |
| Bản đã chọn, chấm lại, chưa sửa | 15/38 | 0,71 |
| Bản đã chọn, chấm lại, **đã sửa lỗi được ghi** | **31/38** | **0,16** |

- 3 cảnh mới: 9/9 đoạn sạch sau khi sửa (trước đó 4/9). Khâu sửa thay 8,8% số từ.
- Điểm bằng code không hơn bốc ngẫu nhiên, nên pipeline cho người chọn đọc mọi nháp không hỏng (`keep` 16) thay vì 4.
- Còn sót 7/38, phần lớn là lỗi vị trí và thời gian (chuông ở trên cao mà thành phố ở dưới sâu).
- Giới hạn: một nửa số bản được chọn là của vòng 1, còn pipeline chỉ viết bằng vòng 2 (8 nháp, viết lại 16). Chưa thử cả tuyến trên một truyện thật.

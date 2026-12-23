# CineWeave × Blender (thử nghiệm, cảnh s1-1)

Mục tiêu: hoạt hình 2D kiểu **sách tranh cổ tích châu Âu**, tranh chỉ sinh **một lần** bằng model ảnh chạy local,
sau đó dùng lại ở mọi cảnh. Blender lo phối cảnh, bố cục, máy quay và ghép lớp.

## Tình trạng

| Bước | Tình trạng |
|---|---|
| 1. Dựng khối 3D bối cảnh và nhân vật từ `elements.json` (`build_assets.py` → `library/*.blend`) | Chạy được |
| 2. Dàn cảnh, máy quay cho 4 shot đầu của s1-1 (`scenes/s1_1.py`) | Chạy được |
| 3. Xuất khung phối cảnh cho model ảnh (`layout.py` → `layout/s1-1/<shot>/`) | Chạy được |
| 4. Sinh tranh nền và tranh nhân vật theo khung đó (`ART.md`) | **Chưa làm**: cần máy có model ảnh |
| 5. Ghép tranh thành lớp 2D trong Blender (nền nhiều lớp, nhân vật cắt rời, máy lia/đẩy) và render | **Chưa làm**: chờ có tranh ở bước 4 |

Thử thêm (`storybook_test.py` → `samples/storybook_test.mp4`): dựng từ tranh có sẵn thuộc phạm vi công cộng
(3 tranh của Arthur Rackham, xem `art_pd/SOURCE.md`). Ra đúng chất phim cổ tích xưa, nhưng nhân vật không phải
nhân vật của truyện, mỗi nhân vật chỉ có một dáng, và tách nền tự động chỉ được 1 trên 3 tranh.

Bản dựng khối 3D ở bước 1-2 **không phải** hình ảnh cuối cùng (quá thô so với yêu cầu). Nó chỉ còn vai trò
"bản nháp bố cục": cho ra nét phối cảnh, độ sâu và vị trí, cỡ người đúng theo máy quay để tranh vẽ bám theo.

## Chạy

Cần Python 3.13 và `pip install bpy` (Blender 5.3 dạng module, render bằng Cycles trên CPU), `ffmpeg`.

```bash
python build_assets.py              # dựng lại thư viện khối 3D + ảnh xem trước library/preview/
python layout.py s1_1               # xuất khung phối cảnh cho từng shot
python render.py s1_1 --still 150   # xem thử một khung của bản dựng khối (out/, không commit)
```

## Thư mục

- `elements.json`: thông số dựng khối của từng Element (id khớp `07-san-xuat/generations.json`).
- `cwb/`: thư viện (vật liệu, nhân vật khớp, bối cảnh, sân khấu, máy quay).
- `scenes/s1_1.py`: ai đứng đâu, làm gì, máy đặt ở đâu. Đây là phần duy nhất viết mới cho mỗi cảnh.
- `layout/s1-1/<shot>/`: `bg_line` (nét), `bg_depth` (độ sâu), `blockout` (tham khảo), `figures.json` (khung bao nhân vật).
- `ART.md`: quy cách tranh và prompt cho bước 4.

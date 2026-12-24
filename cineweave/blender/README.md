# CineWeave × Blender (thử nghiệm, cảnh s1-1)

Mục tiêu: hoạt hình 2D kiểu **sách tranh cổ tích châu Âu**, tranh chỉ sinh **một lần** bằng model ảnh chạy local,
sau đó dùng lại ở mọi cảnh. Blender lo phối cảnh, bố cục, máy quay và ghép lớp.

## Tình trạng

Hướng đang đi: **phông nền là tranh có sẵn** (phạm vi công cộng), **nhân vật sinh một lần** bằng model ảnh mã nguồn mở
chạy tại chỗ, Blender ghép thành lớp phẳng và diễn hoạt kiểu sách tranh.

| Bước | Tình trạng |
|---|---|
| Tìm phông nền có sẵn (`art/bg/`, nguồn trong `art/SOURCE.md`) | 3 tranh, mới dùng 1 |
| Sinh nhân vật một lần (`tools/gen_art.py`) và tách nền (`tools/cutout.py`) → `art/ch/` | Chạy được trên CPU, khoảng 1 phút mỗi tấm |
| Ghép và diễn hoạt 2D trong Blender (`cwb/flat.py`, `scenes/s1_1_flat.py`, `render_flat.py`) | Chạy được: `samples/s1-1_sach-tranh.mp4` (cả cảnh s1-1: 144 giây, 10 shot) |
| Giữ một nhân vật giống nhau giữa các dáng | Trang phục, tóc, màu sắc giữ được nhờ tấm chuẩn + ảnh tham chiếu (`samples/s1-1_nhan-vat.jpg`); khuôn mặt còn xê dịch |
| Điều khiển dáng (quỳ, giơ tay, quay người) | Đạt: khung xương xuất từ bộ khung 3D (`pose_guides.py`) ép model vẽ đúng dáng; đổi lại nhân vật lệch khỏi tấm chuẩn nhiều hơn |
| Bám đúng mô tả nhân vật và bố cục nhiều người | **Chưa đạt**: xem cột "lệch" trong `art/SOURCE.md` |
| Cử động khớp (đầu, tay, chân) | Có: hình cắt rời thành rối gập khớp (`flat.Puppet`), dùng lại chính khung xương đã vẽ ra nó; chỉ hợp với góc xoay nhỏ |
| Miệng nói, chớp mắt | Có cho mặt nhìn chính diện: vẽ lại một lần vùng miệng/mắt (`tools/face_variants.py`) rồi đổi hình theo khung; mặt nghiêng cúi chưa làm được |
| Giọng đọc | Có: Kokoro 82M chạy tại chỗ (`tools/tts.py`), giọng Anh cho người dẫn chuyện và từng nhân vật; miệng mở theo độ to của giọng (`Puppet.lipsync`), không theo từng âm |
| Tiếng | **Chưa làm**: clip chỉ có phụ đề |

Các thử nghiệm trước, giữ lại để tham khảo:
- `samples/storybook_test.mp4`: dựng hoàn toàn từ tranh có sẵn của Arthur Rackham (`storybook_test.py`, `art_pd/`).
- Bản dựng khối 3D (`build_assets.py`, `scenes/s1_1.py`, `layout.py`, `layout/`): quá thô để làm hình ảnh cuối;
  chỉ còn dùng được làm khung phối cảnh. `ART.md` là bộ prompt viết cho hướng đó.

## Chạy

Cần Python 3.13 và `pip install bpy` (Blender 5.3 dạng module, render bằng Cycles trên CPU), `ffmpeg`.

```bash
python build_assets.py              # dựng lại thư viện khối 3D + ảnh xem trước library/preview/
python layout.py s1_1               # xuất khung phối cảnh cho từng shot
python render.py s1_1 --still 150   # xem thử một khung của bản dựng khối (out/, không commit)

# hướng 2D sách tranh (cần thêm: opencv-contrib-python-headless, "rembg[cpu]", torch, diffusers, transformers, peft)
python tools/gen_art.py tools/jobs_s1-1_1-reference.json  # tấm chuẩn -> art/raw/ref/ (chọn, tách nền, lưu art/ref/)
python pose_guides.py                                     # khung xương từng dáng -> art/pose/
python tools/gen_art.py tools/jobs_s1-1_2-poses.json      # các dáng theo tấm chuẩn + khung xương -> art/raw/pose/
python tools/cutout.py art/raw/x.png art/ch/x.png         # tách nền một tấm đã chọn
python tools/rig_cutouts.py art/ch/x.png art/raw/x.png art/pose/<dáng>.json   # gắn khung xương -> art/ch/x.rig.json
python tools/tts.py s1-1                                   # giọng đọc -> audio/s1-1.wav + .json (render_flat tự ghép vào video)
python tools/face_variants.py tools/jobs_s1-1_3-faces.json  # miệng mở, mắt nhắm -> art/raw/face/ (chọn, lưu art/ch/x__open.png ...)
python render_flat.py s1_1_flat                           # ghép và render -> out/s1-1-flat/
```

## Thư mục

- `elements.json`: thông số dựng khối của từng Element (id khớp `07-san-xuat/generations.json`).
- `cwb/`: thư viện (vật liệu, nhân vật khớp, bối cảnh, sân khấu, máy quay).
- `scenes/s1_1.py`: ai đứng đâu, làm gì, máy đặt ở đâu. Đây là phần duy nhất viết mới cho mỗi cảnh.
- `layout/s1-1/<shot>/`: `bg_line` (nét), `bg_depth` (độ sâu), `blockout` (tham khảo), `figures.json` (khung bao nhân vật).
- `ART.md`: quy cách tranh và prompt cho bước 4.

## Nghiên cứu hình: thiết kế phẳng vẽ bằng mã (`design/`)

Thử một hướng khác cho phần hình, chưa nối vào dựng phim: nhân vật và phông vẽ bằng SVG, không dùng model ảnh.
Mỗi nhân vật là một hàm trong `design/draw.py`; mọi dáng là cùng các bộ phận đó với góc khớp khác nhau, nên không lệch giữa các shot.

```bash
python design/draw.py && node design/shot.js     # -> design/out/*.svg, *.png (bản xem: samples/thiet-ke/)
```

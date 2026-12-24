# CineWeave × Blender (thử nghiệm, cảnh s1-1)

Mục tiêu: hoạt hình 2D, tranh chỉ vẽ **một lần** bằng model ảnh mã nguồn mở, sau đó dùng lại ở mọi cảnh.
Blender lo bố cục, máy quay và ghép lớp.

## Hướng hiện tại: truyện tranh động, khung dọc 9:16

Phim mẫu: `samples/s1-1_truyen-tranh.mp4` (cả cảnh s1-1: 144 giây, 10 shot, 1080×1920, có giọng đọc, phụ đề, nhép miệng).

| Phần | Cách làm |
|---|---|
| Tranh | Phông nền và nhân vật cùng một nét truyện tranh (mực đen, màu phẳng), vẽ một lần bằng Qwen-Image-Edit-2509 trên GPU của Kaggle (`design/colab/cell.py`, `design/colab/run.py`). Bản vẽ gốc: `samples/thiet-ke/comic-v*/`. Mỗi dáng là một bản vẽ riêng, vẽ theo tấm chuẩn của nhân vật để giữ mặt, tóc, trang phục |
| Làm nét | `tools/upscale4x.py`: Real-ESRGAN bản anime, chạy CPU |
| Hình cắt rời | `tools/comic_cutouts.py` tách nền giấy → `art/comic/ch/` |
| Phông nền dọc | `tools/comic_plates.py` nối thêm trời và đất vào tranh 16:9, kèm bản mờ `*_soft.jpg` cho cận cảnh → `art/comic/bg/` |
| Nhép miệng | `tools/comic_mouths.py` ghép ba khẩu hình khép/hé/mở vào từng bản vẽ có thoại; khẩu hình còn thiếu do model vẽ lại trên ô cắt quanh đầu (`samples/thiet-ke/comic-mouths/`). Lúc dựng, `Cutout.lipsync` đổi khẩu hình theo từng âm tiết của giọng đọc |
| Giọng đọc | Kokoro 82M chạy tại chỗ (`tools/tts.py`) → `audio/s1-1.wav` + `.json` |
| Dựng | `scenes/s1_1_comic.py` trên `cwb/flat.py`: nhân vật là hình phẳng không bẻ khớp; đổi dáng bằng cách đổi bản vẽ, cộng di chuyển, nhún thở và máy quay; cận cảnh thì phông nền mất nét. Phụ đề nằm ở phần đất phía dưới khung |

Giới hạn hiện nay:
- Có khẩu hình cho 6 bản vẽ; dáng quỳ (`ermyn_kneel`, mặt nghiêng hẳn) chỉ gật nhẹ khi nói.
- Mỗi dáng mới phải vẽ thêm một bản trên Kaggle (vài phút mỗi tấm trên 2×T4) rồi kiểm tra tay, mặt, nét vẽ trước khi dùng.
- Chưa có nhạc và tiếng động.

## Hướng trước: sách tranh (giữ lại để tham khảo)

**Phông nền là tranh có sẵn** (phạm vi công cộng), **nhân vật sinh một lần** bằng model ảnh mã nguồn mở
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
# hướng truyện tranh 9:16 (cần thêm: opencv-contrib-python-headless, torch; phụ đề dùng phông Liberation Serif)
# Kết quả của ba bước đầu đã có sẵn trong art/comic/; chỉ chạy lại khi đổi bản vẽ gốc.
python tools/comic_cutouts.py                  # hình cắt rời -> art/comic/ch/
python tools/comic_plates.py                   # phông nền dọc -> art/comic/bg/
python tools/comic_mouths.py --sheet m.png     # khẩu hình -> art/comic/ch/<hình>__open|half|shut.png, kèm bảng kiểm tra
python render_flat.py s1_1_comic --still 760   # xem thử một khung -> out/s1-1-comic/still_0760.png
python render_flat.py s1_1_comic               # render, ghép giọng đọc và phụ đề -> out/s1-1-comic/s1-1-comic.mp4

# các hướng trước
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

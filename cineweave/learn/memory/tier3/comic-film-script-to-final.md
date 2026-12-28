---
id: comic-film-script-to-final
title: Quy trình làm một phim truyện tranh động 9:16 từ cảnh trong kịch bản tới phim có nhạc - mỗi bước một cửa phải qua
area: pipeline
uses: [sk:comic-film-user-bar, sk:comic-style-anchor, sk:comic-drawing-gate, sk:comic-kaggle-limits, sk:comic-cutout-rules, sk:comic-people-scale, sk:comic-vertical-framing, sk:comic-lipsync-by-sound, sk:comic-sixty-real-frames, sk:comic-story-clear-alone, sk:comic-sound-under-voice, sk:comic-self-review-encoded, sk:comic-container-survival]
status: practiced
---
## Khi nào dùng
Dựng một phim mới, hoặc sửa phim cũ, theo hướng truyện tranh động ở `cineweave/blender`. Rút từ 8 phim "The Thirtieth
Morning" (23–28/12/2026). Fact đứng sau từng bước, kèm lời người dùng và chuyện đã xảy ra, ở
`learn/notes/doc-film-thirtieth-morning.json`. Mọi lệnh chạy trong `cineweave/blender`.

**Luật chung: chưa qua cửa của bước này thì chưa làm bước sau.** Những lần làm lại tốn nhất đều vì thiếu một lượt kiểm: phim s1-2 gửi khi
mới xem vài khung, hình ba tay nằm trong phim đã giao, lời dẫn không ai hiểu.

## Các bước

**0. Chuẩn bị máy** (sk:comic-container-survival)
- Xem cái gì còn: tranh, giọng, tiếng động, phim giao có trong git; khung hình `out/` thì không.
- Cài: Python 3.13 với `bpy`, `opencv-contrib-python-headless`, `torch`, `kokoro-onnx`, `soundfile`, `onnx`, `scipy`, `kaggle`;
  `ffmpeg`; `apt-get install fluidsynth fluid-soundfont-gm`.
- Đoạn tóm tắt lấy khung từ các phim trước: máy mới thì render lại các phim đó trước (`film.py render <cảnh>`).
- CỬA: còn đủ đĩa (mỗi phim khoảng 3–7 GB khung hình), biết phim nào phải render lại.

**1. Lời trước, hình sau** (sk:comic-story-clear-alone)
- Đọc cảnh trong `outputs/the-thirtieth-morning/07-san-xuat/dung-phim.csv` và lời các phim trước, sau.
- Giọng đọc: `python tools/tts.py s2-1`. Lời dẫn viết lại cho dễ hiểu, đoạn tóm tắt đầu, lời kết: khai trong
  `tools/narration.json`, đọc bằng `python tools/narrate.py s2-1`.
- CỬA: chỉ nghe lời, chưa xem hình, một người lạ biết ai, ở đâu, cần gì, sợ gì. Số đếm và đồ vật khớp phim trước.

**2. Kê hình cần vẽ** (sk:comic-style-anchor, sk:comic-kaggle-limits)
- Lập bảng shot: ai có mặt, dáng gì, cầm gì, quay về phía nào, tay nào bị thương. Dùng lại hình đã duyệt trước, chỉ vẽ
  cái thiếu. Khai trong `tools/comic_jobs.py`; tấm khó vẽ thêm một bản dự phòng.
- `KAGGLE_KERNEL=<tài khoản>/<sổ> python tools/kaggle_art.py quota`, rồi `comic_jobs.py <đợt> --kaggle f.py`, `kaggle_art.py push f.py`.
- CỬA: file dưới 1 MB, mỗi tấm tối đa hai ảnh mẫu, ảnh mẫu là hình đã duyệt. Không đụng sổ của phiên khác.
- Trong lúc chờ vẽ: làm giọng (bước 1), phông (bước 4), nháp bố cục (bước 5).

**3. Soát từng tấm ngay khi về** (sk:comic-drawing-gate)
- `kaggle_art.py peek <thư mục mới> <số lần chạy>`; so danh sách đã vẽ với danh sách đã khai, tấm lỗi thì không tự hiện ra.
- Mở từng tấm cỡ lớn: tay, ngón, chân, mặt, tuổi, trang phục, bên bị thương, nét vẽ.
- Hỏng thì sửa bằng mã (`tools/comic_retouch.py`) hoặc vẽ lại. Hỏng hai lần thì ghép từ các hình đã duyệt.
- CỬA: không tấm nào "tạm được". Chưa đạt thì không tách nền.

**4. Tách nền, phông, khẩu hình** (sk:comic-cutout-rules, sk:comic-lipsync-by-sound)
- `tools/comic_cutouts.py` (từng tiến trình một), `comic_plates.py`, `comic_props.py`, `comic_mouths.py --sheet m.png`.
- Soi trên nền màu và nền tối. Miệng khép phóng to phải không còn răng, không còn khe.
- CỬA: `python tools/comic_review.py --todo` trống cho mọi hình cảnh này dùng; chỉ `--ok` hình đã mở ra xem.

**5. Dựng cảnh** (sk:comic-people-scale, sk:comic-vertical-framing)
- `scenes/sX_Y_comic.py`, chép khuôn từ một cảnh gần giống. Đo đầu từng hình để đặt `TALL`; lấy cửa, giường trên phông làm thước.
- `python tools/film.py stills s2-1 bang.jpg <khung đầu, giữa, cuối của từng shot>`.
- CỬA: mọi shot đã xem; không dòng `!!` nào; đầu người bằng nhau ở cùng độ sâu; mép khung sạch; không ai trông như thừa
  tay vì người đứng sau; hình khớp câu đang đọc.

**6. Render** (sk:comic-sixty-real-frames)
- `python tools/film.py render s2-1` chạy nền; sửa một đoạn thì `render s2-1 <đầu> <cuối>`.
- Đổi kiểu chuyển động hay kiểu hình thì gửi mẫu 5–10 giây trước, được duyệt mới render cả phim.
- CỬA: đủ khung, không đoạn nào báo LỖI, không còn hình thế chỗ. Xong ngay với 0 khung nghĩa là còn hình chưa duyệt.

**7. Tóm tắt đầu, lời kết** (sk:comic-story-clear-alone)
- Khai đoạn phim trong `narration.json`: phim, giây đầu, giây cuối; không vắt qua chỗ cắt cảnh.
- `python tools/recap.py s2-1 --sheet bang.png` để xem trước.
- CỬA: mỗi câu đi với đúng hình của nó; ô tên không che vật quan trọng.

**8. Nhạc và tiếng động** (sk:comic-sound-under-voice)
- `python tools/film.py marks s2-1` cho biết hình nào hiện lúc nào; điền `CUES` và `INTRO` trong `tools/soundtrack.py`.
- `python tools/film.py join s2-1` làm trọn: ghép hình, tóm tắt, lời kết, nối, nhạc, kiểm số liệu → `samples/`.
- Mức âm giữ như 8 phim đã duyệt ("Nhạc vừa rồi").
- CỬA: `film.py check` đạt; các tiếng chính rơi đúng khung hình của nó.

**9. Tự xem phim** (sk:comic-self-review-encoded, sk:comic-film-user-bar)
- `film.py sheet samples/<phim> <thư mục>` xem hết các bảng, rồi `film.py frames` mở cỡ thật chỗ có tay, mặt, đông người.
- Năm lượt, mỗi lượt một thứ: cỡ người · tay chân · miệng · mép khung · lời khớp hình.
- Lỗi thì về đúng bước sinh ra lỗi, sửa, render lại đoạn đó, xem lại cả chỗ nối.
- CỬA: không còn lỗi nhìn thấy, hoặc lỗi còn lại đã ghi ra để nói với người dùng.

**10. Giao và ghi nhớ**
- Commit, push; gửi file phim; nói thẳng chỗ còn chưa đạt, và phần nào chỉ đo được chứ không nghe được.
- Người dùng chê hay duyệt: chép nguyên lời vào `observations`, sửa fact liên quan, sửa cửa đã để lọt lỗi. Fact mới đi
  trước, flow sửa theo.

## Khi nào hỏi người dùng
- Hỏi: đổi kiểu hình, đổi khổ hay nhịp hình, tạo sổ Kaggle mới, bỏ một chi tiết của truyện.
- Không hỏi, tự làm: vẽ lại tấm lỗi, sửa cỡ người, chỉnh khung, render lại, đẩy phiên bản mới của sổ đang dùng.
- Không bắt người dùng chạy sổ hay lệnh hộ.

## Bẫy
- Chê cùng một loại lỗi lần thứ hai nghĩa là hướng làm sai, không phải thiếu bản vá: đổi hướng, làm mẫu nhỏ cho duyệt.
- Đổi thời gian một cảnh là phải sửa `CUES`, và cả đoạn tóm tắt của các phim sau lấy hình từ cảnh đó.
- Phim gần 100 MB thì GitHub không nhận (s3-2 đã 73 MB): tăng `CRF` của cảnh.

## Thử lại
`python tools/film.py check` phải báo "đạt" cho cả 8 phim; `python tools/film.py stills s2-1 bang.jpg 100 500 900` phải ra bảng ba khung.

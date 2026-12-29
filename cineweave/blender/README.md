# CineWeave × Blender (thử nghiệm, cảnh s1-1, s1-2, s2-1, s2-2, s2-3, s3-1, s3-2 và s3-3)

Mục tiêu: hoạt hình 2D, tranh chỉ vẽ **một lần** bằng model ảnh mã nguồn mở, sau đó dùng lại ở mọi cảnh.
Blender lo bố cục, máy quay và ghép lớp.

**Làm phim mới hoặc sửa phim cũ thì đọc hai file này trước:**
- Flow (thứ tự làm, cửa phải qua ở mỗi bước, lệnh): `../learn/memory/tier3/comic-film-script-to-final.md`.
- Fact (chuẩn người dùng đã duyệt, thứ đã bị loại, giới hạn của công cụ, lỗi từng gặp): `../learn/notes/doc-film-thirtieth-morning.json`.

Hai file đó là bản gốc. Hỏi theo nghĩa, bằng tiếng Việt, thì dùng bộ tìm kiếm của memory 3 tầng (`../learn/mem3`: embedding + BM25 + GNN + reranker, chạy CPU).
Vector và các bảng dựng ra không nằm trong git: máy mới, hoặc sau khi sửa bản gốc, thì dựng lại.

```bash
bash tools/setup.sh                              # cài mọi thứ và dựng chỉ mục lần đầu
cd ../learn && python -m mem3 build && python -m mem3 train
python -m mem3 query "miệng vẫn mở khi không nói"
```

Fact mới viết trong `notes/`: trường `vi` phải tả lỗi bằng lời người ta hay nói, không chỉ đặt tên; thiếu nó thì câu hỏi tiếng Việt dễ trượt.

Các việc lặp lại ở mọi phim (xem thử, render song song, nối, soi phim, kiểm số liệu) gói trong một lệnh: `python tools/film.py`.

## Hướng hiện tại: truyện tranh động, khung dọc 9:16

Phim mẫu, đều 1080×1920, 60 hình/giây, có giọng đọc, nhạc nền, tiếng động, phụ đề, nhép miệng. Phim đầu mở bằng đoạn giới thiệu truyện; các phim sau mở bằng đoạn tóm tắt phần trước (24 tới 29 giây, ô ghi tên và vai trò nhân vật):
- `samples/s1-1_truyen-tranh.mp4`: cả cảnh s1-1 (ban ngày, 173 giây, 10 shot).
- `samples/s1-2_truyen-tranh.mp4`: cả cảnh s1-2 (nửa đêm, 172 giây, 11 shot, 13 người và 3 con vật).
- `samples/s2-1_truyen-tranh.mp4`: cả cảnh s2-1 (rạng đông sương giá, 125 giây, 10 shot).
- `samples/s2-2_truyen-tranh.mp4`: cả cảnh s2-2 (thành Greyhallow, buồng trên tháp, 200 giây, 10 shot).
- `samples/s2-3_truyen-tranh.mp4`: cả cảnh s2-3 (nửa đêm Gerwin lẻn vào tháp rồi bị bắt, 194 giây, 10 shot).
- `samples/s3-1_truyen-tranh.mp4`: cả cảnh s3-1 (đêm thứ hai mươi chín, Odric bỏ thuốc trước mắt Ermyn, 165 giây, 10 shot).
- `samples/s3-2_truyen-tranh.mp4`: cả cảnh s3-2 (buổi sáng thứ ba mươi trong đại sảnh, Odric bị vạch mặt, cậu bé được cứu, 191 giây, 11 shot).
- `samples/s3-3_truyen-tranh.mp4`: cả cảnh s3-3, cảnh kết của truyện (về nhà, mộ của Wynna, lời xin tha thứ, trao gươm, hoàng hôn, 161 giây, 10 shot; kèm tóm tắt đầu và lời kết là 197 giây).

| Phần | Cách làm |
|---|---|
| Tranh | Phông nền và nhân vật cùng một nét truyện tranh (mực đen, màu phẳng), vẽ một lần bằng Qwen-Image-Edit-2509 trên GPU của Kaggle (`design/colab/cell.py`; danh sách bản vẽ của từng đợt khai trong `tools/comic_jobs.py`, ghép thành `design/colab/run.py`). Bản vẽ gốc: `samples/thiet-ke/comic-v*/`. Mỗi dáng là một bản vẽ riêng, vẽ theo tấm chuẩn của nhân vật để giữ mặt, tóc, trang phục |
| Làm nét | `tools/upscale4x.py`: Real-ESRGAN bản anime, chạy CPU |
| Hình cắt rời | `tools/comic_cutouts.py` tách nền giấy → `art/comic/ch/`. Điểm ảnh ở mép hình lấy lại màu nét mực (không thì trong cảnh đêm quanh tóc, áo đen có một viền xám lấm tấm màu giấy). Từ một hình cắt còn làm ra hình khác mà không vẽ lại: lính đổi màu râu tóc để một đoàn người không lặp mặt (bảng `TONE`), con vật nhắm mắt (bảng `EYES`). Vật vẽ kèm trong bản vẽ mà phông đã có (mảng cột gỗ trước mũi dao) thì bỏ đi, giữ tay và dao (bảng `STRIP`); bóng gạch dưới chân (`CLEAR`), mắt bị bỏ trắng (`FILL`), màu lông chó (`FUR`) cũng chỉnh ở bước này |
| Phông nền dọc | `tools/comic_plates.py` nối thêm trời và đất vào tranh 16:9, kèm bản mờ `*_soft.jpg` cho cận cảnh → `art/comic/bg/`. Phông đêm (`yard_night`, `door_night`) là chính phông ban ngày nhuộm ánh trăng, thêm sao và trăng bằng mã. Phông sương giá của s2-1 (`yard_dawn`, `yard_sun`, `door_dawn`) cũng là phông ban ngày: cỏ và mái cỏ đổi sang màu sương muối, nhuộm ánh rạng đông hoặc nắng sớm (bảng `FROSTS`). Chuồng bò và bìa rừng là tranh mới, đổi bảng màu (`palette`) cho khớp các phông đó. Hai khung chèn (dấu vó ngựa, tấm bản đồ vạch trên sương) vẽ bằng mã: `tools/comic_ground.py`. Buồng tháp của s2-2 có hai phông, hai hướng máy (`bower` nhìn về cửa sổ và giường, `bowerdoor` nhìn ra cửa), bản khuya `bower_night`; bước này dịu ánh than đỏ gắt về cam (`ember`), nâng các khoảng đen kịt lên màu tối để tóc đen, áo đen đứng trước vẫn thấy hình (`lift`). Đạo cụ nhỏ vẽ bằng mã: `tools/comic_cup.py` (cái chén vàng rơi ở s2-3), `tools/comic_props.py` (cánh cửa đóng; bóng gầm giường loang ra nền nhà, để gầm giường không thành một thanh đen cắt ngang khung cận cảnh; hơi nước trên miệng giếng; cột vết khía ba mươi và hai mươi chín) |
| Soát hình | Model vẽ ảnh hay thêm tay, vẽ tay lơ lửng, chừa giấy trắng trong khe. Mỗi hình cắt phải soát tận mắt ở cỡ lớn rồi mới ghi vào sổ duyệt `art/comic/reviewed.json` (`tools/comic_review.py`); `render_flat.py` không render phim khi cảnh còn hình chưa duyệt hoặc đã đổi sau khi duyệt. Lỗi nào xoá hay ghép lại được từ chính bản vẽ thì sửa trong `tools/comic_retouch.py` (`comic_cutouts.py` tự gọi), không thì vẽ lại |
| Nhép miệng | `tools/comic_mouths.py` làm ba khẩu hình khép/hé/mở cho từng bản vẽ có thoại: model vẽ lại miệng trên ô cắt quanh đầu (`samples/thiet-ke/comic-mouths/`, dùng ở s1-1); mượn miệng của một bản vẽ khác cùng dáng; hoặc nắn chính bản vẽ (chạy tại chỗ, không cần GPU, dùng ở s1-2): bản vẽ đang quát thì nâng môi dưới và hàm lên cho tới khi hai môi chạm nhau (miệng khép thật, không còn lộ răng lúc nghỉ giữa câu), bản vẽ khép miệng thì hạ hàm xuống, khe hở tô màu khoang miệng và thêm hàm răng trên; hàm nhô ra trước cổ thì da cổ giãn theo khi hàm nâng lên (`sink`), nét mực bị đứt thì vá lại (`ink`); bản vẽ chỉ hé miệng thì nắn cả hai chiều, khép và mở (`wider`). Lúc dựng, `Cutout.lipsync` đổi khẩu hình theo mốc thời gian của từng âm trong giọng đọc (`flat.mouth_track`: m, b, p và quãng nghỉ thì khép; nguyên âm mở thì mở; còn lại hé), 12 lần đổi một giây |
| Chuyển động mềm | Diễn xuất khai theo khung 12 hình/giây; `flat.smooth` nội suy mềm giữa các mốc (không nội suy qua chỗ cắt cảnh) và phim render đủ 60 hình khác nhau mỗi giây. `cwb/fast.py` ghép lớp bằng OpenCV thay cho Cycles, nhanh gấp nhiều lần (`--cycles` để dùng lại Cycles) |
| Giọng đọc | Kokoro 82M chạy tại chỗ (`tools/tts.py`) → `audio/<cảnh>.wav` + `.json`; file `.json` ghi cả mốc bắt đầu, kết thúc của từng âm (lấy từ chính model đọc) để nhép miệng. Giọng cậu bé Wulfric là một giọng nữ nhẹ nâng cao độ (`PITCH`) |
| Lời dẫn dễ hiểu | Lời dẫn gốc trích từ truyện, câu cụt và cổ. `tools/narration.json` giữ lời dẫn viết lại cùng mốc giây của từng câu; `tools/narrate.py` đọc lại lời dẫn, chép nguyên thoại từ bản gốc → `audio/<cảnh>-film.wav/.json` (tiếng và phụ đề của phim) và `audio/<cảnh>-intro.wav/.json`. Bản gốc `audio/<cảnh>.json` giữ nguyên vì cảnh dựng theo mốc của nó |
| Nhạc nền, tiếng động | `python tools/soundtrack.py <cảnh>` (chạy sau `tools/join_intro.py`; cần `apt-get install fluidsynth fluid-soundfont-gm`) trộn cả đường tiếng rồi thay vào phim, không mã hoá lại hình. Nhạc: `tools/score.py` tự viết bằng mã, một chủ đề "Chén Cổ" cho cả loạt phim, phối theo tâm trạng từng đoạn. Tiếng động: `assets/sounds/`, cắt từ bản thu CC0 (nguồn ghi ở `assets/sounds/NGUON.md`, dựng lại bằng `tools/sounds.py`), thêm ba tiếng tổng hợp ở `tools/sfx.py`. Lúc có người nói, nhạc và tiếng động lùi xuống và nhường riêng dải giọng nói |
| Đoạn mở đầu | `tools/recap.py` ghép từ khung hình của các phim đã render (`out/<cảnh>-comic/f60/`, bảng `recap` trong `narration.json`), thêm ô tên kiểu truyện tranh; `tools/join_intro.py` nối vào đầu phim → `samples/<cảnh>_truyen-tranh.mp4` |
| Dựng | `scenes/s?_?_comic.py` (mỗi cảnh một file, đủ 8 cảnh) trên `cwb/comic.py` và `cwb/flat.py`: nhân vật là hình phẳng không bẻ khớp; đổi dáng bằng cách đổi bản vẽ, cộng di chuyển, nhún thở và máy quay; cận cảnh thì phông nền mất nét. Phụ đề nằm ở phần đất phía dưới khung |
| Cảnh đêm (s1-2) | Hình cắt nhuộm màu theo nguồn sáng (bếp lửa, đuốc, trăng); quầng sáng đuốc bập bùng (`flat.Glow`); xử lý sau render cho đoạn bị đánh ngất: chớp sáng, rung máy, hình nhoè, tối viền, chớp mắt (`cwb/post.py`, hàm `POST` của cảnh) |

Giới hạn hiện nay:
- Có khẩu hình cho 26 bản vẽ (s1-1 và s1-2 mỗi cảnh 6, s2-1 có 4, s2-2 thêm 6, s2-3 thêm 5, s3-1 thêm 5; Ermyn và Wulfric ở s3-1 chép miệng từ bản vẽ có cùng khuôn mặt, bảng `swap`); dáng quỳ (`ermyn_kneel`, mặt nghiêng hẳn) chỉ gật nhẹ khi nói.
- Một dáng là một bản vẽ đứng yên: ở s1-2 người lính giơ gậy vẫn giữ nguyên dáng giơ gậy sau khi đánh.
- Bảy người lính trong đoàn dùng bốn bản vẽ, số còn lại khác nhau ở màu râu tóc. Khung rộng nhất chỉ thấy năm, sáu người trong khi lời thoại nói "tám thanh gươm" (hai người đứng ngoài khung bên phải, một người vòng ra sau nhà).
- Ở s1-2, lời dẫn nói Ermyn được đặt ngồi "trước một kỵ sĩ" nhưng bản vẽ có sẵn cho cô ngồi sau lưng người lính.
- Mỗi dáng mới phải vẽ thêm một bản trên Kaggle (vài phút mỗi tấm trên 2×T4) rồi kiểm tra tay, mặt, nét vẽ trước khi dùng. Bản vẽ theo hai ảnh mẫu phải thu nhỏ ảnh mẫu và khổ ra, không thì tràn bộ nhớ GPU (`job()` tự lo).
- Ở s2-1 người và chó đi bằng cách trượt và nhún một bản vẽ đứng yên, chân không bước. Vết máu trên tóc Gerwin khác hình dạng đôi chút giữa các dáng.
- Ở s2-2, Odric kể công bằng chính bản vẽ đang bưng chén; cảnh cậu bé uống thuốc chỉ thấy chén kề môi, không có hình nuốt. Hai bản vẽ `odric_proud`, `ermyn_know` khai sẵn trong `tools/comic_jobs.py` (đợt `s2-2-last`), có ảnh thì cảnh tự dùng (bảng `SUB`); `odric_proud` còn cần khai khẩu hình.
- Nhạc là đàn điện tử (bộ tiếng FluidR3_GM), chưa phải nhạc công thật. Các tiếng động đặt theo bảng thời gian viết tay, nên khi đổi thời gian một cảnh phải sửa cả bảng `CUES`.
- Ở s2-3, lúc hai người ôm nhau thì không thấy cái rìu, trước và sau đó Gerwin vẫn cầm. Ragnald tuyên án bằng hai bản vẽ có sẵn (`ragnald_bag`, `ragnald_order`).
- Ở s3-2, mái tóc bạc cùng màu giấy của Odric bị thủng khi tách nền thì lấp lại theo đường viền (`locks` trong `comic_retouch.py`); miệng gào giữa râu bạc khép lại bằng cách phủ râu (`bearded`), nụ cười của Wulfric vẽ bằng nét.
- Ở s3-3, chỗ model vẽ sai được ghép lại từ các hình đã duyệt (`gift`, `hands`, `stand` trong `comic_retouch.py`): chuôi gươm, cái bắt tay bằng tay lành của Gerwin, dây treo tay. Tên trên bia mộ và thánh giá của nhà nguyện vẽ bằng mã (`chapel` trong `comic_plates.py`).
- Ở s3-1, Fell ngóc đầu là thân vẽ mới ghép đầu của `fell_sit`; cậu bé nằm yếu là bản vẽ cậu ngủ, mắt vẽ hé bằng mã (bảng `WAKE`).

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
| Nhạc, tiếng động | Không có ở hướng này |

Các thử nghiệm trước, giữ lại để tham khảo:
- `samples/storybook_test.mp4`: dựng hoàn toàn từ tranh có sẵn của Arthur Rackham (`storybook_test.py`, `art_pd/`).
- Bản dựng khối 3D (`build_assets.py`, `scenes/s1_1.py`, `layout.py`, `layout/`): quá thô để làm hình ảnh cuối;
  chỉ còn dùng được làm khung phối cảnh. `ART.md` là bộ prompt viết cho hướng đó.

## Chạy

Hướng truyện tranh: `bash tools/setup.sh` cài đủ (Python 3.13, các bản ghi trong `requirements.txt`, `ffmpeg`, `fluidsynth`, phông chữ). Các hướng trước cần cài thêm như ghi ở từng mục.

```bash
# hướng truyện tranh 9:16 (cần thêm: opencv-contrib-python-headless, torch; phụ đề dùng phông Liberation Serif)
# Kết quả của ba bước đầu đã có sẵn trong art/comic/; chỉ chạy lại khi đổi bản vẽ gốc.
python tools/comic_cutouts.py                  # hình cắt rời -> art/comic/ch/
python tools/comic_plates.py                   # phông nền dọc -> art/comic/bg/
python tools/comic_mouths.py --sheet m.png     # khẩu hình -> art/comic/ch/<hình>__open|half|shut.png, kèm bảng kiểm tra
python tools/comic_props.py                    # đạo cụ vẽ bằng mã (cánh cửa đóng, bóng gầm giường của s1-2) -> art/comic/ch/
python render_flat.py s1_1_comic --still 760   # xem thử một khung -> out/s1-1-comic/still_0760.png
python tools/comic_review.py --todo            # hình chưa duyệt; --sheet bảng.png tên... để soát, --ok tên... khi đạt
python render_flat.py s1_1_comic --fps 60      # render, ghép giọng đọc và phụ đề -> out/s1-1-comic/s1-1-comic.mp4
# cả phim, máy 4 nhân: render song song, rồi ghép giọng, tóm tắt đầu, lời kết, nhạc -> samples/ (cần khung của các phim trước)
python tools/film.py render s1-2
python tools/film.py join s1-2
python tools/comic_ground.py                   # khung chèn của s2-1 (dấu vó ngựa, bản đồ) -> art/comic/bg/, art/comic/ch/
# vẽ thêm bản vẽ mới trên Kaggle: khai trong tools/comic_jobs.py, ghép thành file chạy, đẩy lên rồi lấy tranh về
python tools/comic_jobs.py s2-1-poses --kaggle kaggle_run.py
python tools/kaggle_art.py push kaggle_run.py  # cần KAGGLE_KERNEL=<tài khoản>/<sổ>; status, quota xem trạng thái và giờ GPU còn lại
python tools/kaggle_art.py peek thu_muc_moi 13   # lấy các tranh đã vẽ xong khi lần chạy 13 còn đang chạy (fetch: khi đã xong)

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
- `scenes/s1_1.py` (bản dựng khối), `scenes/s?_?_comic.py`: ai đứng đâu, làm gì, máy đặt ở đâu. Đây là phần duy nhất viết mới cho mỗi cảnh.
- `layout/s1-1/<shot>/`: `bg_line` (nét), `bg_depth` (độ sâu), `blockout` (tham khảo), `figures.json` (khung bao nhân vật).
- `ART.md`: quy cách tranh và prompt cho bước 4.

## Nghiên cứu hình: thiết kế phẳng vẽ bằng mã (`design/`)

Thử một hướng khác cho phần hình, chưa nối vào dựng phim: nhân vật và phông vẽ bằng SVG, không dùng model ảnh.
Mỗi nhân vật là một hàm trong `design/draw.py`; mọi dáng là cùng các bộ phận đó với góc khớp khác nhau, nên không lệch giữa các shot.

```bash
python design/draw.py && node design/shot.js     # -> design/out/*.svg, *.png (bản xem: samples/thiet-ke/)
```

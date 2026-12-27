---
id: short-film-flow-script-to-final
title: Quy trình dựng một phim ngắn 2D từ kịch bản tới bản nét - asset gọi theo tên, bảng phân cảnh, bản nháp, tự soát, người dùng duyệt, render nét
area: pipeline
uses: [sk:scene-thumbnail-board-animatic, sk:scene-shot-size-by-purpose, sk:gp-2d-scene-setup, sk:gp-layer-stack-order-2d-layers, sk:gp-frame-by-frame-keys, sk:gp-flat-unlit-render-and-antialiasing, sk:gp-export-png-sequence-alpha, sk:scene-ortho-camera-manual-parallax-overscan, sk:scene-ground-contact-shadow, sk:light-ground-shadow-length-and-contact, sk:colour-light-vs-local-night-lamp, sk:cam-motivated-move-or-lock-off]
status: practiced
---
## Khi nào dùng
Cần làm một phim ngắn mới (hoặc sửa phim cũ) với nhân vật, bối cảnh và đạo cụ đã có hồ sơ trong `memory/cast/`.
Playbook này nói THỨ TỰ làm và ai quyết ở mỗi bước; cách vẽ từng thứ nằm ở các playbook khác
(`character-construction-model-sheet`, `walk-cycle-contacts-to-loop`, `shadows-follow-light-form-cast-ground`,
`camera-plan-vertical-short-shot`, `night-snow-background-depth-planes`).

## Các bước
1. Asset trước, phim sau: nhân vật (`cast.load`), bối cảnh (`sets.load`), đạo cụ (`props.py`) phải có hồ sơ và vẽ
   được riêng (`python assets.py sheet`, `python cast.py sheet sao`). Thiếu thứ gì thì thêm asset, không vẽ tạm
   trong file phim. (suy ra) — rút từ phim "Chiếc khăn ấm": nền và người tuyết lúc đầu nằm trong file phim nên
   không dùng lại được.
2. Kịch bản là một bảng cảnh: khung đầu, khung cuối, máy quay, hành động, cảm xúc; mỗi cảnh một ý.
   (sk:scene-thumbnail-board-animatic, sk:scene-shot-size-by-purpose)
3. Tạo file phim từ khung mẫu (`python film.py new <tên>`): `SHOTS`, `tracks()`, `camera()`, `build()` trên
   `film.Stage`, `TEXTS`, `BOARD`. (sk:gp-2d-scene-setup, sk:gp-layer-stack-order-2d-layers)
4. Kiểm tra không cần render: `film.py <tên> check` và bộ test. Xương không đổi dài, chân không lún, cảnh nối liền.
   (sk:gp-frame-by-frame-keys)
5. Bảng phân cảnh render từ đúng mã phim (`board`); soát bố cục ở cỡ thật. (sk:scene-thumbnail-board-animatic,
   sk:cam-motivated-move-or-lock-off)
6. Bản nháp 540x960 (`render --draft`) rồi bảng khung trích từ chính file mp4 (`sheet --draft`); khung cận để soát
   diễn xuất (`review`). (sk:gp-flat-unlit-render-and-antialiasing, sk:gp-export-png-sequence-alpha)
7. Tự soát trước khi gửi: tỷ lệ cơ thể, thứ tự lớp của tay, mặt có bị xám, bóng đổ có đúng nguồn sáng và dính chân,
   chân có trượt, chữ có chạm đạo cụ. (sk:scene-ground-contact-shadow, sk:light-ground-shadow-length-and-contact,
   sk:colour-light-vs-local-night-lamp)
8. Người dùng duyệt bản nháp. Chỉ sau đó mới render bản nét (rất lâu: khoảng 4 khung một phút). (suy ra) — hai lần
   render nét bị bỏ dở vì còn lỗi tay và lỗi shading mà bản nháp đã cho thấy.
9. Bản nét: `render` chạy nền, chạy lại chỉ render đoạn còn thiếu; `sheet` in kích thước, số khung, độ dài; soát
   khung trích từ file cuối rồi mới gửi.
10. Ghi lại: nhật ký thực hành, quy tắc mới vào hồ sơ asset, dựng lại chỉ mục và huấn luyện lại GNN.
11. Lời đăng: sau khi người dùng duyệt bản nét, khai `POST` (tiêu đề, hook, mô tả, thẻ) trong file phim rồi chạy
    `film.py <tên> post`; hook chỉ vào một khoảnh khắc đáng chờ trong phim, mô tả chỉ nói điều đúng với phim (độ dài,
    có lặp vòng không, nhạc từ đâu). Gửi kèm phim. (suy ra) — người dùng xin tiêu đề, hook, mô tả ngay sau khi duyệt
    phim "Jingle Loop" và dặn đưa bước này vào công cụ và quy trình.

## Bẫy
- Sửa chữ trên phim không cần render lại: chữ ghép lúc dựng file (`encode`). (suy ra)
- Tách hay sửa mã vẽ dùng chung phải giữ phim đã duyệt y nguyên: render lại vài khung và so từng điểm ảnh với khung
  đã lưu. (suy ra) — đã làm khi tách `sets.py`, `props.py`, `film.py`: 7 khung, sai khác 0.
- Blender hay sập sau khoảng 140 khung trong một tiến trình: render theo đoạn 96 khung. (suy ra)
- Lệnh nền bị dừng sau 2 giờ: chạy lại cùng lệnh, các đoạn đã xong được giữ.

## Thử lại
`python film.py film_template all --draft` phải ra bảng phân cảnh, bản nháp 5 giây 120 khung và một bảng khung.

# Brief: người đọc (reader), bài viết → ghi chú

Bạn học một mảng từ **bài viết trên web** (không phải video) và viết một file ghi chú `notes/doc-<slug>.json` để nạp
vào memory. Người dùng ghi chú là một agent vẽ hoạt hình 2D bằng mã (Python `bpy`, Grease Pencil của Blender 5.3;
thư viện ở `studio/`: `gpkit.py`, `char.py`, `xmas.py`).

## Đọc trước

- `briefs/watcher.md`: schema ghi chú và các quy tắc chung (viết cho người xem video; với bài viết thì không có mốc
  giờ, xem dưới).
- Một file mẫu làm từ bài viết: `notes/doc-animation-principles-timing.json`. Chép đúng cấu trúc của nó: `source`
  (id `doc:<slug>`, `kind: "doc"`, `pages` là danh sách URL đã đọc thật), `summary`, `observations`, `skills` (bằng
  chứng là `{"obs": n}`), `concepts`, `apply_to_code`, `open_questions`.
- Danh sách kỹ năng đã có ở `memory/tier2_semantic.json` (chỉ cần đọc `id` và `title`): **đừng viết lại** thứ đã
  có; chỉ thêm cái mới hoặc cái đi sâu hơn hẳn. Kỹ năng mới có thể ghi `requires` tới id đã có.

## Nguồn

- Trang viết đọc được tự do: Wikipedia, sách hướng dẫn phần mềm (Blender, Krita, OpenToonz, Clip Studio), blog và bài
  hướng dẫn của hoạ sĩ, trang trường dạy hoạt hình. 8–20 trang cho một mảng là vừa.
- Trang nào không tải được thì bỏ qua, không thử lại quá một lần.
- **Không** tải gì từ YouTube, không mở trang YouTube, không lấy phụ đề hay bản chép lời video từ bất kỳ trang nào,
  không dùng yt-dlp.

## Quy tắc

- Viết bằng lời của mình: không chép quá khoảng 15 từ liền nhau từ nguồn. Chỉ ghi kỹ thuật; không tả thiết kế của
  một nhân vật có bản quyền.
- `pages` chỉ gồm trang đã đọc thật. Không bịa số: con số nào là ước lượng của bạn chứ không có trong nguồn thì ghi
  rõ trong câu "(heuristic, not from source)".
- Công cụ đọc trang trả về bản tóm tắt, không phải nguyên văn: số liệu quan trọng nên được thấy ở hai trang, hoặc
  ghi độ tin cậy `medium`/`low`.
- `apply_to_code` (5–10 mục): nói cụ thể kỹ thuật đó thành gì khi nhân vật và cảnh được vẽ bằng mã: hình kín tô
  phẳng + nét viền có độ dày theo từng điểm, vẽ lại mỗi khung từ một bảng tham số dáng, các lớp nền là object riêng,
  camera trực giao có thể key.
- Cỡ file: 35–55 quan sát, 10–18 kỹ năng (id dạng `sk:<mảng>-<việc>`), 8–12 khái niệm.

## Kiểm trước khi báo xong

- File là JSON hợp lệ; mọi bằng chứng `{"obs": n}` chỉ tới quan sát có thật; tên kỹ năng không trùng id đã có ở
  tầng 2.
- Từ `cineweave/learn`: `../../.venv/bin/python -m unittest discover -s tests` vẫn qua.
- Không sửa file nào khác, không commit, không chạy `mem3 build` hay `mem3 train`.

## Báo lại (ngắn)

URL đã đọc thật, số quan sát / kỹ năng / khái niệm, và thứ tìm mà không thấy.

## File tạm

Thư mục tạm của phiên được nhiều reader chạy song song dùng chung. Mọi file phụ (script dựng note, bản nháp) phải nằm
trong một thư mục con riêng đặt theo id của note (ví dụ `<scratchpad>/doc-anime-hair-detail-strands/`). Ngày
2026-12-26 hai reader cùng ghi `build_note.py` ở gốc thư mục tạm, một note bị ghi đè tạm thời bằng nội dung của note
khác trước khi được dựng lại.

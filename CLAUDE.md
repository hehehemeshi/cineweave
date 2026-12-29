# CineWeave: hướng dẫn cho agent

Repo có hai phần: `cineweave/` (pipeline viết truyện, xem `cineweave/README.md`) và `cineweave/blender/` (dựng truyện thành phim
truyện tranh động 9:16). Trả lời người dùng bằng tiếng Việt.

## Khi được giao việc về phim ("dựng cảnh tiếp", "sửa phim", "làm phim mới"...)

Tự làm trọn từ đầu tới phim giao, theo đúng thứ tự này:

1. **Đọc trước khi làm**
   - Flow: `cineweave/learn/memory/tier3/comic-film-script-to-final.md`. Mười một bước, mỗi bước một CỬA. Chưa qua cửa thì chưa làm bước sau.
   - Fact: `cineweave/learn/notes/doc-film-thirtieth-morning.json`, phần `skills`. Chuẩn người dùng đã duyệt, hướng đã bị loại, lỗi từng gặp.
2. **Cài máy** (khoảng một phút, chạy lại được): `bash cineweave/blender/tools/setup.sh`. Tạo `.venv` ở gốc repo, kiểm 8 phim, dựng chỉ mục memory.
   Mọi lệnh sau dùng `.venv/bin/python`.
3. **Vướng ở đâu thì hỏi memory ở đó**, bằng tiếng Việt, trước khi tự nghĩ cách mới:
   `cd cineweave/learn && ../../.venv/bin/python -m mem3 query "miệng vẫn mở khi không nói"`
4. **Làm theo flow**, dùng `cineweave/blender/tools/film.py` (stills, render, join, sheet, frames, marks, check).
5. **Tự xem phim rồi mới gửi** (bước 9 của flow). Gửi file kèm những lỗi còn lại, nói thẳng.
6. **Ghi lại điều mới học**: xem mục dưới.

Tự quyết, không cần hỏi: vẽ lại tấm lỗi, sửa cỡ người, chỉnh khung, render lại, đẩy phiên bản mới của sổ Kaggle đang dùng.
Phải hỏi: đổi kiểu hình, đổi khổ hoặc nhịp hình, tạo sổ Kaggle mới, bỏ chi tiết của truyện. Đừng bắt người dùng chạy lệnh hay sổ hộ.

## Luật cứng

- Không dùng hình chưa mở ra xem ở cỡ lớn. Không `comic_review.py --ok` hình chưa xem.
- Không quay lại khối 3D, tranh cổ ghép nhân vật sinh ra, hay người vẽ bằng mã: cả ba đã bị từ chối.
- Không render khi còn hình thế chỗ. Render xong ngay với 0 khung nghĩa là còn hình chưa duyệt.
- Không đưa lên git: khoá API, tên tài khoản Kaggle, `out/`, chỉ mục memory (`learn/memory/index/`, `tier1_episodic.jsonl`, `tier2_semantic.json` trên nhánh này).
- Không dừng sổ Kaggle hay tiến trình của phiên khác.

## Vẽ trên Kaggle

`tools/kaggle_art.py` cần hai biến môi trường:
- `KAGGLE_KERNEL=<tài khoản>/<sổ>`: tên sổ nằm trong ghi nhớ của Claude Code về repo này (`kaggle-art-runner`); không thấy thì hỏi người dùng.
- `KAGGLE_API_TOKEN`: trên máy đám mây khoá thật do proxy điền vào, nên đặt một chuỗi giả là được. Nếu bị 401 thì xin khoá qua công cụ của môi trường, không xin trong chat.

## Ghi lại điều mới học

Người dùng chê hoặc duyệt, hay một cách làm tỏ ra sai:
1. Thêm một mục vào `observations` trong file fact: chuyện gì, khi nào, nguyên lời người dùng.
2. Sửa hoặc thêm `skills` liên quan. Trường `vi` tả vấn đề bằng lời người ta hay nói; thiếu nó thì hỏi tiếng Việt sẽ trượt.
3. Sửa cửa của flow đã để lọt lỗi. Fact trước, flow sau.
4. Dựng lại chỉ mục: `cd cineweave/learn && ../../.venv/bin/python -m mem3 build && ../../.venv/bin/python -m mem3 train`.
5. Commit và push cùng phim.

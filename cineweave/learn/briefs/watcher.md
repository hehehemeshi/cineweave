# Brief: người xem video (watcher)

Bạn xem một video hướng dẫn và ghi lại thứ học được, để nạp vào memory 3 tầng của `cineweave/learn`.
Mục đích cuối: một agent vẽ bằng mã (Python `bpy`, Grease Pencil của Blender 5.3) dùng các ghi chú này để
tự phác thảo nhân vật, tô màu và diễn hoạt 2D. Vì vậy ghi chú phải **cụ thể tới mức làm theo được**:
con số, tỉ lệ, thứ tự bước, tên công cụ, lỗi hay gặp.

## Đầu vào

`cache/<id>/pack.md` (lời nói có mốc giờ, kèm chỉ dẫn khung hình) và `cache/<id>/sheets/sheet_NN.jpg`
(mỗi bảng 4 khung hình có nhãn mốc giờ). Đường dẫn tính từ `cineweave/learn/`.

1. Đọc hết `pack.md`.
2. **Xem mọi bảng** trong `sheets/` bằng công cụ Read (đây là phần "xem" video: hình vẽ, giao diện, thao tác
   không có trong lời nói).
3. Chỗ nào cần nhìn kỹ hơn (chữ trên giao diện, một nét vẽ, tỉ lệ nhân vật):
   `python tools/watch.py frame <id> <mm:ss> [--crop x,y,w,h]` rồi Read file nó in ra.
   Muốn xem chuyển động (khoảng cách giữa các hình, nhịp): `python tools/watch.py clip <id> <mm:ss> <giây> [--fps 6]`.
   Chạy bằng `/home/user/cineweave/.venv/bin/python`, đứng ở `cineweave/learn/`.
   Với video thao tác trên phần mềm (`blender-gp`), bảng hình không đủ nét để đọc số: mỗi lần người dạy nhắc tới
   một bảng điều khiển hay một giá trị, hãy `frame` đúng mốc đó (thường 8–15 lần mỗi video) và ghi con số đọc được.

## Đầu ra

Một file `notes/<id>.json` (viết bằng công cụ Write), đúng khuôn dưới đây. Nội dung viết bằng tiếng Anh
(giữ đúng thuật ngữ gốc), riêng trường `vi` viết tiếng Việt.

```json
{
  "source": {"id": "yt:<id>", "kind": "youtube", "title": "...", "channel": "...", "url": "...",
             "duration": 748, "area": "blender-gp | sketch | color | animation | scene | pipeline",
             "software_seen": "ví dụ: Blender 3.x (giao diện cũ) | Clip Studio Paint | giấy bút",
             "watched": {"sheets": 13, "zooms": 2, "clips": 1}},
  "summary": "3-5 câu, lời của bạn: video dạy gì, theo trình tự nào, điều gì đáng giá nhất.",
  "observations": [
    {"t0": 83, "t1": 124, "mode": "said | shown | both",
     "text": "Một điều cụ thể đã được nói hoặc được thấy trong đoạn này, viết lại bằng lời của bạn.",
     "frame": "01:54"}
  ],
  "skills": [
    {"name": "kebab-case-ngan-gon", "title": "Tên kỹ năng", "vi": "Tên tiếng Việt",
     "area": "blender-gp | sketch | color | animation | scene | pipeline",
     "kind": "technique | principle | workflow | tool | pitfall",
     "goal": "Dùng khi nào, để đạt gì.",
     "steps": ["Bước 1 ...", "Bước 2 ..."],
     "why": "Nguyên lý đứng sau: vì sao làm thế thì đẹp/đúng.",
     "pitfalls": ["Lỗi hay gặp và cách tránh"],
     "tools": ["Blender: Draw Mode > Fill tool", "phím Ctrl+Tab"],
     "params": {"ví dụ": "bóng đổ lệch hue về phía lạnh 10-20 độ, giảm value 15-25%"},
     "requires": ["tên-kỹ-năng-hoặc-khái-niệm-cần-biết-trước"],
     "evidence": [{"t": 83, "what": "shown: ..."}],
     "confidence": "high | medium | low"}
  ],
  "concepts": [{"name": "line-of-action", "def": "Định nghĩa một câu."}],
  "apply_to_code": ["Quy tắc cụ thể khi vẽ bằng mã: ví dụ 'độ dày nét = 1.0 ở mặt hứng sáng, 1.8 ở mặt khuất và ở chỗ hai khối chồng nhau'."],
  "open_questions": ["Điều video không trả lời mà người vẽ cần biết."]
}
```

## Quy tắc

- **Chỉ ghi điều video thật sự nói hoặc cho thấy.** Mỗi kỹ năng phải có `evidence` với mốc giờ (giây).
  Điều bạn tự suy ra ghi `confidence: "low"` và nói rõ trong `why`.
- `observations`: 15–40 mục cho một video 10–30 phút; mỗi mục một điều, có mốc giờ. Ưu tiên điều **thấy** được
  trên hình (mode `shown`/`both`): tỉ lệ, hình khối, màu cụ thể (ước lượng hex nếu được), giá trị tham số.
- `skills`: 5–15 mục, mỗi mục đủ nhỏ để làm trong một lần, đủ cụ thể để kiểm được. Không ghi lời khuyên chung chung
  ("luyện tập nhiều").
- Viết lại bằng lời của bạn. Không chép nguyên văn quá 15 từ liên tiếp của video.
- `apply_to_code`: 3–8 quy tắc chuyển điều đã học thành tham số khi vẽ bằng mã (toạ độ, tỉ lệ, số khung hình,
  độ dày nét, quan hệ màu). Đây là phần quan trọng nhất cho bước ứng dụng.
- `observations` xếp theo `t0` tăng dần. `t0`, `t1`, `evidence.t` tính bằng giây, đúng trong vòng vài giây
  (code nối bằng chứng với quan sát theo mốc giờ).
- `area`: chọn mục gần nhất; xuất file, nhập ảnh tham chiếu, cài đặt render thì ghi `pipeline`.
- `params`: chuỗi → chuỗi, ví dụ `"position": "0.10-0.15 (thấy 0.13)"`.
- Giao diện trong video có thể là Blender đời cũ. Ghi tên nút, tên bảng **đúng như thấy trên hình**; không tự đặt
  tên thuộc tính `bpy`. Chỗ nào cần biết tên API thì ghi vào `open_questions`.
- Phụ đề tự động hay sai tên riêng và tên công cụ (ví dụ "Moy Bridge" là Muybridge): sửa lại khi chắc chắn.
- Nếu video lấy nhân vật có bản quyền làm ví dụ: chỉ ghi **kỹ thuật**, không mô tả thiết kế nhân vật đó để vẽ lại.
- Phần quảng cáo, kêu gọi đăng ký, màn hình kết, chuyện ngoài lề: bỏ qua.
- Không sửa file nào khác ngoài `notes/<id>.json`. Không commit.

Câu trả lời cuối: một dòng cho mỗi video — id, số observations, số skills, và 1 điều đáng giá nhất.

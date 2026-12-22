# Kế hoạch: story book Giáng sinh với ba model mở (2026-12-22)

Đây là kế hoạch để bạn đọc và quyết. Chưa có phần nào trong kế hoạch này được chạy, trừ các mục ghi "đã có".

## 0. Tóm tắt

**Mục tiêu:** làm một story book (truyện có tranh từng trang) kể một câu chuyện Giáng sinh có ý nghĩa, tình cảm, chất cổ tích trung cổ, dùng được cho mục đích thương mại, mọi model chạy trên Colab (T4 16 GB, L4 24 GB, A100 40 GB).

**Ba model, ba vai:**

| Vai | Việc | Model đề xuất | Giấy phép | GPU |
|---|---|---|---|---|
| 1. Writer | Viết văn theo giọng một tác giả, từ thẻ cắt ra từ memory | Qwen3-14B-Base + LoRA (Morris đã có; Dunsany chờ train) | Apache 2.0 | Train: L4/A100. Viết: T4 trở lên |
| 2. Hoạ sĩ | Vẽ tranh từng trang, giữ nhân vật giống nhau qua các trang | FLUX.2 klein 4B (dự phòng: Qwen-Image-Edit-2511) | Apache 2.0 | T4 trở lên |
| 3. Đạo diễn | Chia truyện thành trang; quyết định mỗi trang kể gì, vẽ gì, chữ nào đi với tranh nào | Lần đầu: Claude (như pipeline hiện nay). Sau đó thử Gemma 4 31B | Gemma 4: Apache 2.0 theo các bài tổng hợp, chưa đối chiếu file LICENSE | L4/A100 |

**Thứ tự làm:** A (writer) và B (memory của truyện) chạy song song → C (luồng trang) → D (tranh) → E (ghép sách) → F (đánh giá) → G (thay Claude bằng model mở ở vai 3, tuỳ chọn).

**Sản phẩm cuối:** một thư mục `upload-g4/output/<tên truyện>/09-story-book/` gồm `book.html` (mở bằng trình duyệt, in ra PDF được), ảnh từng trang, và `pages.json`.

## 1. Đã có gì, còn thiếu gì

| Phần | Tình trạng |
|---|---|
| Memory, bộ kiểm, 35 bước pipeline tới storyboard và video | Đã có, 248 test đạt |
| Writer Morris (`v4`, `v5-unit`) | Đã train, adapter trên Drive của nhóm |
| Dữ liệu Dunsany (đã lọc cho khớp khuôn world): 178 cặp train, 18 val, 10 thẻ held-out, kèm văn thô và cặp chung | Đã có ở `data/rehearsal-dunsany/`; thẻ chưa có người duyệt |
| Đăng ký writer `dunsany`, notebook `colab/train_writer_dunsany_g4.ipynb` | Đã có; notebook chưa chạy thử trên Colab |
| Adapter Dunsany | **Chưa có** (chưa train) |
| Luồng trang của story book (`pages`) | **Chưa có**: memory mới có `shots`, `keyframes`, `cine` cho video |
| Notebook vẽ tranh | **Chưa có**: bước hình hiện chỉ sinh prompt cho Kling và Seedance |
| Bước ghép sách | **Chưa có** |

## 2. Giai đoạn A: writer

Mục đích: có ít nhất một writer đủ tốt cho truyện Giáng sinh. Morris dùng được ngay; Dunsany là giọng thứ hai.

| Bước | Việc | Ai làm | Ở đâu | Xong khi |
|---|---|---|---|---|
| A1 | Người đọc duyệt mẫu 20 thẻ Dunsany bằng `scripts/review_sheet.py`; sửa hướng dẫn gắn thẻ nếu sai có hệ thống | Bạn | Máy | Tỉ lệ thẻ sai dưới mức bạn chấp nhận |
| A2 | Tải 3 file dữ liệu lên `author-memory/dunsany/`, chạy notebook train | Bạn | Colab L4 hoặc A100 | Có `runs/dunsany-qwen3-14b/lora_pairs/`; loss kiểm giảm rồi dừng |
| A3 | Chấm: `scripts/score_rehearsal.py` trên 10 thẻ held-out (Delta so với văn thật, tỉ lệ chép nguyên văn) và đọc mù | Claude chạy, bạn đọc mù | Máy | Văn sau train gần Dunsany hơn văn trước train; chép gần 0 |
| A4 | Dựng dữ liệu unit cho Dunsany bằng `scripts/sft_units.py` (cần bỏ đường dẫn Morris ghi cứng), train lượt unit | Claude dựng, bạn train | Máy, rồi Colab | Có `lora_unit`; writer dừng đúng độ dài thẻ unit |
| A5 | Chọn writer cho truyện Giáng sinh: viết cùng 6 thẻ bằng Morris `v5-unit` và Dunsany, đọc mù | Bạn | Máy | Chọn một trong hai |

Lưu ý:
- A4 có thể bỏ ở lần đầu: khi đó Dunsany chạy như `v4` (bám thẻ unit kém hơn), hoặc truyện đầu dùng Morris.
- Nhiều đoạn Dunsany có người kể xưng "I" chen vào văn ngôi ba. Nếu A3 cho thấy writer học thói này, lọc các cặp đó ra rồi train lại.
- Bước đọc văn thô (`raw_author.txt`) chưa có cho Dunsany; phải bỏ văn của *The Book of Wonder* trước khi dùng.

## 3. Giai đoạn B: memory của truyện Giáng sinh

Mục đích: một world mới qua bộ kiểm với 0 lỗi, có tuyến tình cảm và mùa lễ.

| Bước | Việc | Ai làm | Xong khi |
|---|---|---|---|
| B1 | Viết file wish: tiền đề, nhân vật, giọng, kết, danh sách bắt buộc (mẫu: `runs/pipe-elder-thirty/wish.md`) | Bạn quyết nội dung, Claude soạn | Bạn duyệt wish |
| B2 | `pipeline worlds/<tên> new --wish … --lora <writer> --chapters 3`, rồi chạy tới hết `script_fix_commit` | Claude (Story Architect, Creative Director, người đọc kịch bản) | `memory.py check` 0 lỗi; mọi tuyến khép |

Giáng sinh và tình cảm đi vào memory bằng các phần đã có, không cần sửa schema:

| Ý | Ghi ở đâu trong memory | Code kiểm gì |
|---|---|---|
| Mùa lễ (Yule hoặc một lễ tự đặt, Đêm Vọng, Đêm thứ Mười hai) | `world/meta.json` → `calendar.named_days`, `kind: "feast"` | Thẻ in "Hôm nay là…"; đánh nhau ngày lễ bị cảnh báo `FEAST_FIGHT` |
| Lời hẹn có hạn ("trước bình minh ngày lễ") | lời thề có `deadline` {from, days, time} | Cảnh báo `DEADLINE` nếu giải sau hạn |
| Hẹn ước, vật làm tin | `oath` kiểu `love_service` kèm `token`, `secret`, `confidants` | Vật tin về tay người thề; `OATH_SEEN` |
| Tình cảm đổi qua các chương | `relations` (`type`, `feeling`, `obstacle`) và thay đổi `relation` | Ma trận quan hệ tính lại theo từng cảnh |
| Người thương không đứng nhìn | `holds_back` | `PROTECTOR_IDLE` |
| Ý nghĩa của truyện | `world/themes.json` (`question`, `in_relations`) | Không kiểm; người đọc và CD phán |

Hai điều phải giữ để khớp các world hiện có: tên kiểu Old English hoặc Norse, không dùng tên có thật; "Christmas" hiện đại (ông già Noel, cây thông trang trí) không thuộc thế giới này, dùng Yule hoặc lễ tự đặt.

Tuỳ chọn sau lần đầu: thêm vào pack `medieval` bậc quan hệ (chưa gặp → gặp → hẹn ước → thử thách → đoàn tụ) và phép kiểm đi kèm.

## 4. Giai đoạn C: luồng trang (vai 3)

Mục đích: memory có thêm phần `visual/pages-NN.json`, mỗi chương một file, là "kịch bản" của story book.

Đề xuất dạng dữ liệu một trang (cần bạn duyệt trước khi thêm vào schema):

```json
{"id": "p07", "scene": "s2-1", "beats": ["b3", "b4"],
 "text_clauses": [12, 13, 14],
 "layout": "full_bleed | text_left | text_bottom | spread",
 "illustration": {"moment": "một câu: khoảnh khắc được vẽ",
                  "entities": ["c_…", "sp_…"],
                  "composition": "ai ở đâu trong khung, cỡ cảnh, góc nhìn",
                  "light": "…", "mood": "…"},
 "page_turn": "điều khiến người đọc muốn lật trang"}
```

| Bước | Việc | Ai làm | Xong khi |
|---|---|---|---|
| C1 | Thêm `pages` vào `schema/memory.schema.json` và `scripts/make_schema.py` | Claude | `memory.py schema` nhận file mẫu |
| C2 | Brief vai "Book Designer" (`docs/role-briefs/book_designer.md`): chia mỗi cảnh thành trang từ kịch bản theo nhịp và văn đã ghép | Claude | Brief in ra không còn chỗ trống |
| C3 | Bộ kiểm `pagecheck` (theo mẫu `sbcheck.py`) | Claude | Có test |
| C4 | Thêm scope `book` và các bước `pages` → `pages_review` → `pages_commit` vào `pipeline.py` | Claude | `pipeline … run` dừng đúng ở bước agent |

`pagecheck` kiểm:
- mọi mệnh đề của văn cuối cùng nằm trong đúng một trang, theo thứ tự (dùng lại cách đánh số mệnh đề của bước lời dẫn);
- mọi sự kiện then chốt (`key`) có một trang vẽ nó;
- `entities` của trang có mặt trong cảnh, và ngoại hình lấy theo trạng thái lúc đó;
- số trang trong khoảng đã đặt (đề xuất 24 hoặc 32, tính cả bìa) và chữ mỗi trang không quá một ngưỡng (đề xuất 80 từ).

Chữ trên trang lấy nguyên văn từ bản đã ghép, cắt theo mệnh đề; vai 3 chỉ chọn số mệnh đề, không viết lại văn. Quy tắc này đã dùng cho lời dẫn video và giữ đúng luật "văn của Qwen giữ nguyên".

## 5. Giai đoạn D: tranh (vai 2)

Mục đích: mỗi trang một ảnh, nhân vật và phong cách nhất quán cả cuốn.

| Bước | Việc | Ai làm | Ở đâu | Xong khi |
|---|---|---|---|---|
| D1 | Chốt phong cách: 3 ảnh thử từ `visual/style.json` (bảng màu, chất liệu) theo 2–3 hướng vẽ | Bạn chọn | Colab T4 | Chọn một hướng |
| D2 | Bảng nhân vật: mỗi nhân vật 1 ảnh chuẩn toàn thân từ `look` trong memory; mỗi nơi chính 1 ảnh | Notebook | Colab T4/L4 | Bạn duyệt từng nhân vật |
| D3 | Sinh ảnh từng trang: prompt dựng bằng code từ `pages` + `style`, kèm ảnh chuẩn của các `entities` làm tham chiếu; 4 bản mỗi trang | Notebook | Colab T4/L4 | Mỗi trang có 4 bản |
| D4 | Chọn bản: Claude xem ảnh và đối chiếu với `illustration` (đủ người, đúng trang phục, đúng khoảnh khắc), đề xuất; bạn quyết | Claude, bạn | Máy | Mỗi trang một ảnh được duyệt |
| D5 | Sửa trang hỏng: vẽ lại theo ảnh tham chiếu, tối đa 2 vòng | Notebook | Colab | Không còn trang bị đánh dấu |

Việc cần làm trước D1:
- Viết `colab/make_illustrate_notebook.py` → `colab/illustrate_book.ipynb`, theo đúng khuôn các notebook hiện có: đọc job từ Drive, ghi kết quả về Drive, Run all lại thì chạy tiếp.
- `authormem/book.py`: dựng job vẽ (`pages_in.jsonl`) từ memory, như `production.py` đang dựng prompt cho video.
- Đọc file LICENSE của FLUX.2 klein 4B trên trang gốc và ghi lại vào `docs/`; không dùng bản 9B (phi thương mại).

Nếu FLUX.2 klein không giữ được nhân vật: chuyển sang Qwen-Image-Edit-2511 (cần L4 trở lên; VRAM chưa có số).

## 6. Giai đoạn E: ghép sách

| Bước | Việc | Xong khi |
|---|---|---|
| E1 | `authormem/book.py` dựng `book.html` từ `pages` + ảnh đã duyệt + văn: một trang HTML tự chứa, có CSS in | Mở bằng trình duyệt, in ra PDF đúng khổ |
| E2 | Bìa, trang tên sách, trang ghi nguồn (model, giấy phép, tác giả mà writer học giọng) | Có trong `book.html` |
| E3 | Thêm bước `book` vào `pipeline.py` và mục `09-story-book` vào bước `package` | `pipeline … run` báo `all stages done` |
| E4 (tuỳ chọn) | Giọng đọc từng trang bằng Kokoro-82M (Apache 2.0, chạy được trên T4) | Mỗi trang một file âm thanh |

Giữ luật của repo: chỉ dùng thư viện chuẩn của Python ở phần code chạy trên máy; thư viện ngoài chỉ có trong notebook Colab.

## 7. Giai đoạn F: đánh giá

| Đo gì | Cách đo | Đã có? |
|---|---|---|
| Văn bám memory | bộ kiểm, người đọc lạnh, `draft-check` | Có |
| Giọng tác giả | Delta và tỉ lệ chép nguyên văn | Có |
| Trang phủ hết truyện | `pagecheck` | Làm ở C3 |
| Tranh đúng mô tả | Claude đối chiếu ảnh với `illustration`, ghi đạt hay không theo từng mục | Làm ở D4 |
| Nhân vật nhất quán | Người đọc xem lưới ảnh của từng nhân vật qua mọi trang | Chưa |
| Cả cuốn | 2 người đọc độc lập: hiểu truyện không, tranh có khớp chữ không, ý nghĩa có tới không | Chưa |

## 8. Giai đoạn G (tuỳ chọn): thay Claude ở vai 3 bằng model mở

Chỉ làm sau khi cuốn đầu xong, để có mốc so sánh.

1. Chạy lại riêng bước `pages` bằng Gemma 4 31B trên L4 (dự phòng: Mistral Small 3.2 24B), cùng brief, cùng memory.
2. So với bản của Claude: tỉ lệ JSON hợp schema ngay lần đầu, số lỗi `pagecheck`, và đọc mù hai bản luồng trang.
3. Quyết theo số liệu. Các vai nặng hơn (Story Architect, Creative Director) để sau cùng.

## 9. Việc cần bạn quyết

| # | Câu hỏi | Đề xuất của tôi |
|---|---|---|
| 1 | Truyện đầu dùng writer nào? | Morris `v5-unit` (đã train, không vướng bản quyền ở đâu); Dunsany train song song |
| 2 | Bán ở đâu? | Nếu có EU hoặc Anh: chưa dùng writer Dunsany (ông mất 1957, ở đó sách còn bản quyền tới khoảng 2028). Đây là nhận định của tôi, không phải tư vấn pháp lý |
| 3 | Số trang và độ tuổi người đọc | 24 trang, mỗi trang tối đa 80 từ |
| 4 | Ngôn ngữ của sách | Tiếng Anh (writer chỉ học văn tiếng Anh); bản tiếng Việt là bước dịch riêng |
| 5 | Phong cách tranh | Chốt ở D1 |
| 6 | Vai 3 lần đầu | Claude; thử model mở ở giai đoạn G |
| 7 | Ngân sách token Claude | Tham khảo: phạm vi `prose` ước khoảng 1,3 triệu; phần luồng trang và duyệt tranh chưa đo |

## 10. Rủi ro

| Rủi ro | Dấu hiệu | Cách xử lý |
|---|---|---|
| Nhân vật đổi mặt giữa các trang | Lưới ảnh nhân vật không đều | Tăng số ảnh tham chiếu; đổi sang Qwen-Image-Edit; giảm số nhân vật mỗi trang |
| Writer Dunsany kém sau train (dữ liệu chỉ bằng khoảng hai phần ba Morris tính theo số từ) | Delta không gần Dunsany hơn; chép cao | Dùng Morris cho cuốn đầu; gắn thẻ thêm đoạn |
| Giấy phép model khác với bài tổng hợp | File LICENSE gốc ghi khác | Đọc file gốc trước khi phát hành; có model dự phòng cho từng vai |
| Chữ mỗi trang quá dài vì văn Qwen dày | `pagecheck` báo vượt ngưỡng | Tăng số trang, hoặc hạ `length` của thẻ unit |
| Colab hết GPU hoặc ngắt phiên | Notebook dừng giữa chừng | Mọi notebook ghi về Drive và chạy tiếp được |

## 11. Thứ tự và ước lượng

Ước lượng thô, chưa đo; số buổi là buổi làm việc của bạn cộng Claude.

| Đợt | Việc | Ước lượng | Phụ thuộc |
|---|---|---|---|
| 1 | B1 wish; A2 train Dunsany (chạy nền trên Colab) | 1 buổi | Quyết định 1–4 |
| 2 | B2 dựng world tới kịch bản; viết văn bằng writer đã chọn; ghép; người đọc | 2–3 buổi, 2 lượt Colab | Đợt 1 |
| 3 | C1–C4 schema, brief, `pagecheck`, bước pipeline | 1–2 buổi | Quyết định 3 |
| 4 | D notebook vẽ, bảng nhân vật, tranh từng trang | 2–3 buổi | Đợt 2, 3 |
| 5 | E ghép sách; F đánh giá | 1 buổi | Đợt 4 |
| 6 | A3–A5 chấm Dunsany; G thử model mở ở vai 3 | 1–2 buổi | Không chặn cuốn đầu |

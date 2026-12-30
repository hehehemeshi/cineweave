# cineweave/learn: học vẽ và diễn hoạt từ video, nhớ bằng memory 3 tầng

Module này để agent **tự học** cách dựng hoạt hình 2D bằng Blender (Grease Pencil), phác thảo nhân vật và tô màu,
rồi dùng thứ đã học để tự vẽ. Nó không đụng tới pipeline truyện ở `cineweave/authormem`.

```
xem video ──► ghi chú ──► memory 3 tầng ──► truy hồi khi vẽ ──► luyện tập ──► ghi kết quả về memory
 tools/        notes/       mem3/ + memory/     python -m mem3 query     studio/        memory/practice.jsonl
```

## Tình trạng (2026-12-25)

| Phần | Tình trạng |
|---|---|
| Tool xem video (`tools/watch.py`) | Chạy được, đã thử trên 1 video |
| Danh sách video (`sources.json`) | 33 video đã chọn cho 5 mảng |
| Video đã xem và ghi chú | **1 / 33**. Sau video đầu, YouTube đòi xác nhận "không phải bot" nên 32 video còn lại chưa tải được. Thêm 10 video về thiết kế nhân vật anime tìm ngày 2026-12-25 nằm ở mục `queued` của `sources.json`, cũng chưa tải được vì cùng lý do; chủ đề đó đã học từ bài viết. Ngày 2026-12-26 thêm 20 video về dựng hình, nét vẽ và nếp vải vào `queued`, cùng tình trạng; cùng ngày thêm 17 video về mắt, tóc, bàn tay, tô bóng cel, bảng thiết kế và chất liệu len (tổng 47 video ở `queued`) |
| Nguồn đã học (`notes/`) | 27 nguồn: 1 video, 3 bộ ghi chú từ sách hướng dẫn Blender (Grease Pencil), 23 bộ từ bài viết trên web (chi tiết mắt và mặt anime, tóc ba cấp khối–lọn–sợi, bàn tay–cổ–vai, mật độ chi tiết và chất liệu, lớp hoàn thiện kiểu phim và phông vẽ, dựng hình bằng khối và nhịp dáng, chất lượng nét và độ dày nét, nếp vải và trang phục, thiết kế nhân vật anime và tỉ lệ 6 đầu, mặt–mắt–tóc anime, phối cảnh cho nhân vật và phông nền, quy trình anime từ phác tới tô màu, nguyên lý diễn hoạt, dựng hình và tô màu, hiệu ứng, phông nền và chiều sâu, máy quay và bố cục, ánh sáng và bóng, biểu cảm, chu kỳ đi và chạy, nhân vật theo các góc nhìn, kịch bản màu, sức nặng và giãn cách) |
| Memory 3 tầng (`mem3/`, `memory/`) | 2441 mục, 8449 cạnh: 1644 quan sát, 34 lần luyện tập, 391 kỹ năng, 314 khái niệm, 22 playbook, 9 hồ sơ diễn viên |
| Thư viện vẽ (`studio/`) | `gpkit.py` (vẽ và render Grease Pencil bằng mã), `char.py` (nhân vật vẽ từ bảng tham số dáng), `xmas.py` (đoạn phim), `checks.py` (đo bố cục trên khung đã render, đo tách sáng tối của bảng màu), `finish.py` (lớp hoàn thiện kiểu phim: ghép nhân vật lên phông vẽ, sáng viền, quầng sáng, tuyết theo chiều sâu, hạt) |
| Diễn viên (`memory/cast/`, `studio/cast.py`) | Nhân vật Sao lưu thành hồ sơ: tỉ lệ xương, khuôn mặt, tóc cố định; 3 bộ trang phục và 10 biểu cảm gọi theo tên; bộ xương cứng. Bảng mẫu: `samples/cast_sao_outfits.jpg`, `cast_sao_emotions.jpg`, `cast_sao_poses.jpg`. Có thêm góc 3/4 để đi ngang khung. Chưa dùng trong phim |
| Chuyển động (`studio/motion.py`, `studio/gait_test.py`) | Đi và chạy sinh từ pha, bàn chân trụ khoá trên mặt đất; nhân vật tự vào bước, tăng tốc, hãm, dừng. Clip: `samples/motion_scene_test.mp4` (8 giây), `samples/motion_walk_run_cycles.mp4`, bảng dáng chính `samples/motion_gait_keys.jpg`, 12 khung của một vòng chạy `samples/motion_run_12_frames.jpg`. Chưa có đi về phía trái, quay người, nhảy |
| Phim ngắn (`studio/short.py`) | "Chiếc khăn ấm", 36 giây, 9 cảnh: kịch bản `studio/short_script.md`, bảng phân cảnh `samples/short_board.jpg`, bản nháp `samples/short_draft.mp4`, đổ bóng trước và sau khi sửa `samples/short_shading_before_after.jpg`, `samples/short_ground_shadow_before_after.jpg`, cận mặt `samples/short_shading_closeup.jpg`. Bản nét chưa render: chờ người dùng duyệt phần đổ bóng |
| Nhân vật anime dựng khối (`studio/anime.py`, `studio/solid.py`, `studio/turn.py`) | Sao tỉ lệ 6 đầu, hồ sơ `memory/cast/characters/sao_anime.json` + trang phục `outfits/winter_anime.json`. Đầu, tóc, thân, khăn là khối chiếu lại mỗi khung nên quay góc nào cũng là một người. Cảnh mẫu 10 giây "ngoái lại mỉm cười" có hai bản từ cùng một danh sách hình: phác chì `samples/anime_turn_sketch.mp4` và tô màu phẳng `samples/anime_turn_colour.mp4`; khung chính `samples/anime_turn_frames.jpg`. Người dùng nhận xét bản đầu "chưa đạt chuẩn" (2026-12-26). Bản 2 sau khi học dựng hình và nét: thân hai khối xoắn được, áo có eo, đai, nếp và đường may nằm trên bề mặt khối, tay áo hai mép lệch, đuôi khăn là dải vải lật mặt, nét dày mỏng theo lớp nét và theo đèn, bản phác ba mức nét; mới có năm khung chính so sánh trước/sau ở `samples/anime_turn_compare_v2.jpg`, hai video vẫn là bản đầu. Người dùng nhận xét bản 2 "chưa đạt đến độ detail chuẩn xác" và nêu đích là mức anime điện ảnh (2026-12-26). Bản 3: mắt nhiều lớp, tóc thêm cấp lọn và sợi, găng tay dựng theo bàn tay, chi tiết trang phục, bốn tông màu, và lớp hoàn thiện kiểu phim `studio/finish.py` (phông vẽ nhoè theo chiều sâu, sáng viền, quầng sáng, hạt); mới có bốn khung chính và một ô cận mặt ở `samples/anime_turn_compare_v3.jpg`. Người dùng nhận xét góc nghiêng của mắt, các bộ phận và miệng còn lệch so với kỹ thuật hoạ (2026-12-26); bản 3b dựng lại mặt theo đường giữa, tỉ lệ ba phần và phối cảnh 3/4 (`samples/anime_turn_face_construction_v3b.jpg`). Chưa có chân, bàn chân, tai, ngón tay. Chưa bản nào được duyệt |
| Phim thử | `samples/xmas.mp4` (bản 3: sửa màu và bóng): 6 giây, 144 khung, 24 khung/giây, 1080x1920. `samples/xmas_v2.mp4` và `samples/xmas_v1.mp4` là hai bản trước để so. Kèm `samples/xmas_storyboard.jpg` (khung chính) và `samples/character_sheet.jpg` |

Các bộ ghi chú từ bài viết trên web được đọc qua công cụ tóm tắt trang, không phải nguyên văn: con số trong đó là
con số bản tóm tắt báo lại. Chỗ nào nguồn không cho số thì ghi chú đánh dấu "heuristic, not from source"; công thức
người đọc tự suy ra từ hình học (ví dụ đường ranh sáng tối trên khối cầu) cũng được đánh dấu là tự suy ra. Người đọc
là agent làm theo `briefs/reader.md`, mỗi bộ ghi chú liệt kê các trang đã đọc trong `source.pages`. Trang
docs.blender.org chặn công cụ đọc trang, nên bộ ghi chú thứ ba về Grease Pencil đọc bản 4.3 của sách hướng dẫn và
mã nguồn Blender; tên hàm nào dùng được ở bản 5.3 đã thử lại và ghi ở `studio/API-NOTES.md` mục 11.

## 1. Xem video: `tools/watch.py`

```bash
python tools/watch.py search "blender grease pencil fill tool"    # tìm
python tools/watch.py pack <id>                                    # tải phụ đề + video, cắt khung hình, đóng gói
python tools/watch.py packall                                      # mọi video trong sources.json, lần lượt
python tools/watch.py frame <id> 02:21 [--crop x,y,w,h]            # tua lại, lấy một khung ở độ nét gốc
python tools/watch.py clip  <id> 06:10 3 --fps 6                   # bảng các khung liên tiếp: xem chuyển động
```

`pack` cho ra `cache/<id>/` (không commit):

- **Lời nói**: phụ đề của YouTube (ưu tiên phụ đề người làm, rồi tới phụ đề tự động); video không có phụ đề thì
  dùng Whisper chạy tại chỗ. Lời được chia đoạn khoảng 40 giây, ngắt ở chỗ nghỉ, cuối câu, hoặc ranh giới chương.
- **Hình**: video được đọc ở 1 khung/giây cỡ rất nhỏ để đo hình thay đổi bao nhiêu. Khung hình chính được rải theo
  thang pha giữa lượng thay đổi cộng dồn và thời gian: đoạn đang vẽ, đang thao tác được nhiều khung hơn; đoạn tĩnh
  vẫn có khung. Mỗi khung lấy ở lúc hình ổn định nhất quanh mốc đó. Khung trùng và khung một màu bị bỏ.
- **Bảng hình** `sheets/sheet_NN.jpg`: 4 khung một bảng, có nhãn mốc giờ.
- **`pack.md`**: lời nói và chỉ dẫn khung hình đan theo thời gian. Đây là thứ người học đọc.

Người học là một agent Claude làm theo `briefs/watcher.md`: đọc `pack.md`, xem mọi bảng hình, tua lại chỗ cần nhìn
kỹ, rồi viết `notes/<id>.json`. Ghi chú viết bằng lời của người học, mỗi điều có mốc giờ làm bằng chứng. Video và
phụ đề gốc không được giữ trong repo.

## 2. Memory 3 tầng: `mem3/`

| Tầng | Chứa gì | File |
|---|---|---|
| 1. Episodic (đã thấy gì) | Từng điều quan sát trong video, có mốc giờ; từng lần luyện tập và kết quả | `memory/tier1_episodic.jsonl`, `memory/practice.jsonl` |
| 2. Semantic (biết gì) | Thẻ kỹ năng (mục đích, các bước, vì sao, lỗi hay gặp, tham số), khái niệm, và đồ thị nối chúng | `memory/tier2_semantic.json` |
| 3. Procedural (làm thế nào) | Playbook: quy trình gộp từ nhiều kỹ năng của nhiều nguồn, đã qua luyện tập | `memory/tier3/<id>.md` |

Ba model máy học, đều chạy CPU:

| Model | Việc | Ở đâu |
|---|---|---|
| **Embedder** `intfloat/multilingual-e5-small` | Vector nghĩa của mọi mục và của câu hỏi (hỏi tiếng Việt, mục tiếng Anh vẫn khớp). Còn dùng để gộp kỹ năng trùng ý giữa các video và nối cạnh `requires`, `similar` | `mem3/models.py`, `mem3/store.py` |
| **GNN** R-GCN 2 lớp, tự viết bằng torch | Vector của mỗi mục tính từ chữ của nó và từ các mục nối với nó (bằng chứng, kỹ năng cần trước, khái niệm, playbook). Học tự giám sát bằng dự đoán cạnh. Dùng để kéo về mục có liên quan mà chữ không giống, gom cụm kỹ năng thành đề xuất playbook, và gợi ý cạnh còn thiếu | `mem3/gnn.py`, `mem3/consolidate.py` |
| **Reranker** `BAAI/bge-reranker-base` | Đọc lại từng cặp (câu hỏi, ứng viên) và xếp hạng lần cuối | `mem3/retrieve.py` |

Đồ thị có 8 loại cạnh: `has_episode` (video → quan sát), `next` (quan sát kế tiếp), `evidence_of` (quan sát → kỹ năng,
nối theo mốc giờ), `requires`, `mentions` (kỹ năng → khái niệm), `similar`, `uses` (playbook → kỹ năng),
`practiced` (lần luyện tập → thứ đã dùng).

Truy hồi một câu hỏi: embedder + BM25 + GNN mỗi cái cho một danh sách, gộp bằng RRF, 30 ứng viên đầu qua reranker.
Mục đã luyện tập thành công được cộng điểm, hỏng nhiều bị trừ.

Câu hỏi không phải nút trong đồ thị. GNN được dạy thêm một cách nhìn: mã hoá một nút khi không cho xem hàng xóm mà
vẫn phải tìm ra các nút nối với nó. Câu hỏi được mã hoá theo đúng cách đó.

```bash
cd cineweave/learn
python -m mem3 build                 # notes/ -> tầng 1, 2; nạp tầng 3 và sổ luyện tập
python -m mem3 train                 # học GNN; in so sánh dự đoán cạnh giữa vector chữ và GNN
python -m mem3 query "tô bóng cel shading cho nhân vật"      # playbook + kỹ năng + bằng chứng từ video
python -m mem3 search "onion skin"   # danh sách phẳng, kèm hạng ở từng chặng
python -m mem3 eval                  # bảng so sánh các chặng trên memory/evalset.json
python -m mem3 cluster               # cụm kỹ năng (GNN) -> đề xuất playbook tầng 3
python -m mem3 practice --task "..." --used sk:a,pb:b --outcome win --note "..."
```

Mục đi lên tầng trên thế nào:

- **Video → tầng 1 và 2**: người xem viết ghi chú; `build` tách quan sát, gộp kỹ năng trùng ý, nối đồ thị.
- **Tầng 2 → tầng 3**: `cluster` gom kỹ năng thành cụm; người gộp (agent) đọc cụm và viết playbook. Code không tự
  viết playbook.
- **Luyện tập → mọi tầng**: mỗi lần vẽ thử là một mục tầng 1, nối tới kỹ năng và playbook đã dùng; kết quả đạt hay
  hỏng đổi thứ hạng của chúng ở lần truy hồi sau.

### Đo thử

Bộ câu hỏi `memory/evalset.json`: 120 câu (60 tiếng Việt, 60 tiếng Anh; 50 hỏi một kỹ năng bằng lời khác, 40 hỏi
một việc cần 2–4 kỹ năng, 30 hỏi kèm kỹ năng phải biết trước), đáp án là id mục tầng 2. 60 câu sau được viết thêm khi
có 10 nguồn mới, mỗi nguồn 6 câu. Người viết bộ này chỉ đọc thẻ kỹ năng, không chạy tìm kiếm, và tránh dùng lại chữ
trong tên thẻ. `python -m mem3 eval` (424 mục tầng 2–3), đo trước khi ghi 5 lần luyện tập của phim bản 3 và chưa
đo lại sau đó:

| Cấu hình | recall@5 | recall@10 | MRR@10 | nDCG@10 |
|---|---|---|---|---|
| embedder | 0,319 | 0,437 | 0,304 | 0,294 |
| BM25 | 0,331 | 0,374 | 0,379 | 0,333 |
| embedder + BM25 | 0,312 | 0,457 | 0,358 | 0,340 |
| embedder + BM25 + GNN | 0,369 | 0,523 | 0,367 | 0,369 |
| embedder + BM25 + reranker | 0,478 | 0,565 | 0,553 | 0,485 |
| embedder + BM25 + GNN + reranker | **0,507** | **0,605** | **0,568** | **0,505** |

Đọc bảng: reranker vẫn là thứ giúp nhiều nhất. Lần này GNN giúp ở cả hai chỗ: không có reranker nó nâng recall@10
từ 0,457 lên 0,523, có reranker từ 0,565 lên 0,605.

Lần đo trước, khi memory mới có 5 nguồn (142 mục tầng 2–3) và 60 câu hỏi, cấu hình đủ bốn chặng đạt recall@5 0,578,
recall@10 0,688, MRR@10 0,618, nDCG@10 0,570. Số lần này thấp hơn ở mọi cấu hình. Hai lần đo không so thẳng được:
kho mục lớn gấp ba và bộ đề khác. Chưa đo riêng 60 câu cũ trên memory mới, nên chưa biết phần giảm là do kho lớn hơn
hay do 60 câu mới khó hơn.

Dự đoán cạnh bị giấu khi học GNN trên memory hiện tại (`memory/index/gnn_report.json`): vector chữ thuần
MRR 0,241, hits@10 0,406; GNN MRR 0,281, hits@10 0,609; GNN khi không cho xem hàng xóm (cách
mã hoá câu hỏi) MRR 0,236, hits@10 0,494. Con số này dao động giữa các lần học: sáu lần học trước đó trên đồ thị
gần giống cho GNN MRR từ 0,292 tới 0,358 và hits@10 từ 0,572 tới 0,624.

**Đo lại ngày 2026-12-25, sau khi thêm 4 nguồn về anime và phối cảnh** (525 mục tầng 2–3, vẫn 120 câu cũ):

| Cấu hình | recall@5 | recall@10 | MRR@10 | nDCG@10 |
|---|---|---|---|---|
| embedder | 0,293 | 0,396 | 0,282 | 0,269 |
| BM25 | 0,323 | 0,356 | 0,362 | 0,316 |
| embedder + BM25 | 0,305 | 0,401 | 0,347 | 0,317 |
| embedder + BM25 + GNN | 0,329 | 0,469 | 0,340 | 0,335 |
| embedder + BM25 + reranker | 0,460 | 0,575 | 0,515 | 0,464 |
| embedder + BM25 + GNN + reranker | **0,465** | **0,594** | **0,534** | **0,485** |

Mọi cấu hình thấp hơn bảng trên một chút (đủ bốn chặng: recall@5 0,507 → 0,465, recall@10 0,605 → 0,594). Bộ đề chưa
có câu nào hỏi về 47 kỹ năng mới, nên chúng chỉ đóng vai mục gây nhiễu; cần viết thêm câu hỏi cho 4 nguồn này mới
biết memory trả lời phần anime tốt tới đâu. Thứ tự các cấu hình không đổi: reranker giúp nhiều nhất, GNN nâng
recall@10 ở cả hai trường hợp. Dự đoán cạnh bị giấu trên đồ thị mới (1708 mục, 5700 cạnh): vector chữ thuần MRR 0,232,
hits@10 0,375; GNN MRR 0,299, hits@10 0,551; GNN không xem hàng xóm MRR 0,247, hits@10 0,496.

**Đo lại ngày 2026-12-26, sau khi thêm 3 nguồn về dựng hình, nét và nếp vải** (607 mục tầng 2–3, vẫn 120 câu cũ):

| Cấu hình | recall@5 | recall@10 | MRR@10 | nDCG@10 |
|---|---|---|---|---|
| embedder | 0,278 | 0,379 | 0,280 | 0,262 |
| BM25 | 0,312 | 0,346 | 0,353 | 0,307 |
| embedder + BM25 | 0,292 | 0,399 | 0,346 | 0,312 |
| embedder + BM25 + GNN | 0,354 | 0,472 | 0,327 | 0,329 |
| embedder + BM25 + reranker | 0,460 | **0,560** | 0,506 | 0,453 |
| embedder + BM25 + GNN + reranker | **0,466** | 0,556 | **0,508** | **0,458** |

Đủ bốn chặng: recall@5 giữ nguyên (0,465 → 0,466), recall@10 giảm (0,594 → 0,556), MRR giảm (0,534 → 0,508). Lần này
GNN không còn nâng recall@10 sau reranker (0,560 so với 0,556), chỉ còn nâng ở cấu hình không có reranker. Bộ đề vẫn
chưa có câu nào hỏi về 93 kỹ năng mới của 7 nguồn gần đây (47 + 46); chúng chỉ là mục gây nhiễu, nên bảng này đo việc memory
lớn lên có làm loãng câu trả lời cũ không, chưa đo phần mới. Dự đoán cạnh bị giấu (1983 mục, 6738 cạnh): vector chữ
thuần MRR 0,219, hits@10 0,360; GNN MRR 0,290, hits@10 0,562; GNN không xem hàng xóm MRR 0,222, hits@10 0,473.

**Đo lại lần nữa ngày 2026-12-26, sau khi thêm 5 nguồn về chi tiết mắt–mặt, tóc, bàn tay–cổ–vai, chất liệu và lớp
hoàn thiện kiểu phim** (736 mục tầng 2–3, vẫn 120 câu cũ):

| Cấu hình | recall@5 | recall@10 | MRR@10 | nDCG@10 |
|---|---|---|---|---|
| embedder | 0,275 | 0,369 | 0,261 | 0,249 |
| BM25 | 0,315 | 0,340 | 0,339 | 0,295 |
| embedder + BM25 | 0,283 | 0,382 | 0,337 | 0,302 |
| embedder + BM25 + GNN | 0,348 | 0,449 | 0,332 | 0,320 |
| embedder + BM25 + reranker | 0,435 | 0,522 | 0,477 | 0,429 |
| embedder + BM25 + GNN + reranker | **0,453** | **0,549** | **0,489** | **0,444** |

Đủ bốn chặng: mọi chỉ số giảm nhẹ so với lần đo trước (recall@5 0,466 → 0,453, recall@10 0,556 → 0,549, MRR 0,508 →
0,489, nDCG 0,458 → 0,444). GNN lại nâng cấu hình có reranker (recall@10 0,522 → 0,549). Bộ đề chưa có câu nào hỏi về
162 kỹ năng mới của 12 nguồn gần đây, nên bảng này vẫn chỉ đo việc memory lớn lên làm loãng câu trả lời cũ tới đâu:
có loãng, mỗi lần thêm nguồn mất khoảng 1–2 điểm phần trăm. Dự đoán cạnh bị giấu (2441 mục, 8449 cạnh): vector chữ
thuần MRR 0,219, hits@10 0,331; GNN MRR 0,277, hits@10 0,519; GNN không xem hàng xóm MRR 0,212, hits@10 0,457.

Bộ câu hỏi chỉ 120 câu và mỗi cấu hình mới đo một lần, nên chênh lệch vài phần trăm giữa các cấu hình chưa nói được
gì chắc chắn.

## 3. Vẽ: `studio/`

```bash
cd cineweave/learn/studio
python sheet.py                      # bảng nhân vật: 4 dáng, 2 kiểu ánh sáng -> out/sheet.png
python xmas.py --still 80            # một khung đủ nét -> out/xmas_0080.png (khoảng 12 giây)
python xmas.py --draft               # bản nháp nửa độ phân giải để soát chuyển động (khoảng 1 giây/khung)
python xmas.py                       # bản đủ nét -> out/xmas.mp4 (khoảng 12 giây/khung trên CPU)
python xmas.py --range 46 80         # chỉ render lại một đoạn
python checks.py safebox out/xmas_frames   # đầu nhân vật có nằm trong vùng an toàn của khung dọc không
python checks.py values out/xmas_frames/f0001.png   # sáng tối của ba băng: trời, nhân vật, tuyết tiền cảnh
python checks.py palette             # tỉ lệ tương phản của các cặp màu kề nhau, dưới trăng và dưới đèn ấm
```

Không có hình vẽ tay hay ảnh AI nào: mọi nét là toạ độ do mã tính ra rồi đưa vào Grease Pencil.

- **Nhân vật** (`char.py`): một bảng tham số dáng (ép-giãn, nhún, nghiêng, góc hai tay, mắt, miệng...) sinh ra toàn
  bộ hình. Mỗi bộ phận là một đường kín dùng chung cho mảng tô, mảng bóng và nét viền. Nét viền màu tím sẫm, đậm
  nhạt theo hướng sáng. Hình được vẽ lại ở mỗi khung nên nét rung nhẹ như vẽ tay.
- **Ánh sáng**: giữ màu gốc của nhân vật, nhân với màu sáng và màu bóng của hai trạng thái (đêm trăng, đèn ấm) rồi
  pha theo thời gian. Khi đèn cây lên, ánh trăng thành viền sáng mảnh ở mép mũ, tóc, áo.
- **Bóng** (từ bản 3): hướng sáng có ba chiều. Trên khối tròn (mặt, thân áo, mũ, găng, quả châu) mép bóng tính
  theo hình học của khối phồng. Bóng của bộ phận này đổ lên bộ phận kia (đầu lên khăn và áo, tay lên thân, vành mũ
  lên tóc mái, tóc mái lên trán, gấu áo lên chân) là đường bao vật chắn trượt ra xa đèn rồi cắt theo vật nhận. Bóng
  trên tuyết là hình chiếu của dáng nhân vật, cây và hộp quà theo cùng một hướng sáng.
- **Chuyển động** (`xmas.py`): 20 dáng chính, nội suy tham số theo kiểu vào/ra riêng từng chặng, góc khớp quay theo
  đường ngắn nhất. Vẽ on twos, riêng cú nhảy và cú nhún on ones. Đuôi khăn là chuỗi 3 đoạn, quả bông là lò xo, nên
  chúng tự trễ rồi lắng.

Đoạn phim: cô bé áo đỏ ôm ngôi sao, nhún lấy đà, nhảy gắn sao lên đỉnh cây thông, cây sáng đèn, cô bé reo mừng.

Những gì học được đã đổi gì trong phim (ghi đủ ở `memory/practice.jsonl`):

| Học từ | Áp dụng |
|---|---|
| Sách hướng dẫn Blender | Thứ tự nét là thứ tự che, mảng tô kín, màu theo từng nét, glow cho trăng, cửa sổ, đèn cây |
| Nguyên lý diễn hoạt | Dáng bật nhảy duỗi hết người khi chân còn chạm đất; chớp mắt nhắm ngay rồi mở qua hình hé nửa; nhắm mắt lúc chạm đất trước dáng ngỡ ngàng; hai tay không soi gương nhau; đầu và tay tới đích trễ hơn thân; khăn bị kéo theo cú nhảy |
| Dựng hình và tô màu | Bóng một tông theo hướng sáng; viền sáng ánh trăng ở phía đối diện đèn chính; nét viền có màu; siết khung hình dọc |

Đợt học thứ hai (10 bộ ghi chú từ bài viết) đổi gì từ bản 1 (`samples/xmas_v1.mp4`) sang bản 2 (`samples/xmas.mp4`):

| Học từ | Áp dụng ở bản 2 |
|---|---|
| Hiệu ứng | Lúc gắn sao: vệt sáng hút vào, đúng một khung loé, vòng sáng bung rồi đứt, tia bốn cánh bay ra, xoay và co lại. Tuyết bung khi chạm đất. Sao trời và từng bóng đèn nhấp nháy theo chu kỳ, pha riêng |
| Máy quay và bố cục | Máy đứng yên khi nhân vật hành động, chỉ đẩy vào sau khi cô bé đứng lại; rung 7 khung lúc chạm đất; mặt tuyết giữ ở 75% chiều cao khung để chừa đáy cho chữ của nền tảng |
| Ánh sáng và bóng | Bóng đổ trên tuyết đổi hướng và độ dài khi đèn cây lên; bóng tiếp xúc dưới chân; dải tối dưới vành mũ |
| Biểu cảm | Mày nghiêng theo cảm xúc (quyết tâm, ngỡ ngàng); mắt, mày, miệng, đầu đổi lệch nhau 1-3 khung; cười hai dáng xen kẽ; dáng đứng dồn hông, vai nghiêng ngược |
| Phông nền | Hai dải tuyết tiền cảnh tối hơn làm lớp gần nhất |

Bản 3 (sửa màu và bóng, từ hai playbook `shadows-follow-light-form-cast-ground` và
`colour-script-short-piece-values-first`) đổi gì so với bản 2 (`samples/xmas_v2.mp4`):

| Chỗ sai ở bản 2 | Bản 3 |
|---|---|
| Mảng bóng là dải rộng cố định bám theo mép, không đổi khi đèn đổi | Mép bóng trên khối tròn tính theo hướng sáng ba chiều; bề rộng đổi theo đèn |
| Không có bóng của bộ phận đổ lên bộ phận, trừ một dải dưới vành mũ | Đầu đổ bóng lên khăn và áo, tay lên thân, gấu áo lên chân, tóc mái lên trán, vành mũ lên tóc theo hướng đèn |
| Bóng trên tuyết là hình elip; bóng cây nằm ngay dưới gốc, không cùng hướng với bóng cô bé | Bóng là hình chiếu của dáng; cô bé, cây, hộp quà cùng hướng dưới trăng; tự tách khỏi chân khi nhảy |
| Đốm sáng ở mắt nằm bên phải trong khi trăng ở bên trái | Đốm sáng nằm về phía đèn chính, đổi bên khi đèn cây lên |
| Áo đỏ và đồi xa sau lưng gần bằng nhau về sáng tối (tỉ lệ 1,13) | 1,62 dưới trăng, 1,34 dưới đèn ấm: đồi sáng lên, áo giữ nguyên màu |
| Quả châu đỏ và lá thông 1,10; khăn và áo 1,22 | 1,86 và 1,60: lá thông sẫm lại, quả châu và khăn sáng lên |
| Đỉnh đồi xa cắt ngang giữa mắt và cằm; rặng thông xa tối hơn cả đồi lẫn trời | Sau đầu chỉ còn trời; rặng thông nhạt dần về màu trời |

Các tỉ lệ trên là tỉ lệ tương phản độ chói tính từ mã màu bằng `checks.py palette`, không phải đo trên mắt người.

Chưa áp dụng: chu kỳ đi và chạy (phim không có bước đi), bảng xoay nhân vật, kịch bản màu theo từng nhịp, hướng nhìn
của con ngươi, bóng của cô bé đổ lên cây, bóng hai tông; đèn cây là nguồn gần nhưng đang tính như nguồn xa.

`checks.py safebox` trên 144 khung bản 3: đầu nhân vật luôn nằm trong dải dọc an toàn (v 0,156..0,567 so với
0,15..0,65); 38 khung mép mũ lấn lề trái (bản 2: 34 khung; vị trí nhân vật không đổi, phần chênh là các khung đứng
yên có mép mũ ở u 0,106, sát mốc 0,111), nhiều nhất ở dáng nhún lấy đà (u 0,043). Bản 3 không sửa bố cục.

Chỗ còn yếu, đã biết: bóng trên tuyết là vệt mỏng vì mặt tuyết nhìn gần ngang, ở cỡ điện thoại khó nhận ra hình
dáng; nhân vật chỉ có một góc nhìn; cụm tuyết bung trông hơi giống bong bóng trên khung tĩnh; mày
mảnh nên khó thấy độ nghiêng ở cỡ điện thoại; một bóng đèn chồng lên quả châu; nền chưa có phối cảnh. Blender bị
segfault ở cả hai lần render liền 144 khung (khung 140 ở bản 2, khung 139 ở bản 3), phải render nốt bằng `--range`. Chuyển động mới được
soát trên bảng khung hình, chưa có người xem bản chạy thật.

### Diễn viên: nhân vật lưu thành hồ sơ (`studio/cast.py`)

Mục tiêu đang theo (người dùng đặt ngày 2026-12-25): một phim demo 2D dài 30–60 giây, nét chibi, cùng một nhân vật
qua mọi cảnh, chỉ đổi trang phục và biểu cảm theo kịch bản; người dùng duyệt từng bản.

Đoạn phim Giáng Sinh bị chê hai điểm: chi tiết cơ thể không đều và diễn hoạt làm người trông như cao su. Nguyên
nhân nằm ở `char.py`: cả người bị ép-giãn theo một hệ số, tay là ống uốn không có khuỷu, chân co ngắn khi nhún, và
tỉ lệ cơ thể nằm cứng trong mã nên không có gì để gọi lại. `cast.py` làm lại phần này:

```bash
python cast.py list          # nhân vật, trang phục, biểu cảm đang lưu
python cast.py check sao     # độ dài xương trên 406 dáng phải bằng hồ sơ; luật tỉ lệ phải đạt
python cast.py sheet sao     # ba bảng: trang phục, biểu cảm, dáng kèm bộ xương -> out/cast_sao_*.png
```

- **Hồ sơ** ở `memory/cast/`: `characters/sao.json` (tỉ lệ xương, khuôn mặt, tóc, màu da, độ dày nét, luật),
  `outfits/*.json` (mỗi món đồ một kiểu và một màu), `emotions.json` (10 biểu cảm, mỗi cái là một bộ tham số mặt).
  `mem3 build` nạp chúng vào memory thành mục tầng 3 loại `asset` (`as:character:sao`, `as:outfit:winter`...), nên
  `mem3 query "nhân vật mặc gì"` trả về đúng hồ sơ và đường dẫn file.
- **Bộ xương cứng**: cánh tay, cẳng tay, đùi, ống chân, thân, đầu có độ dài lấy từ hồ sơ. Dáng chỉ đổi góc khớp và
  vị trí bàn chân; gối do IK hai khúc xương đặt, bàn chân đứng yên khi hông hạ. Không còn tham số kéo giãn.
- **Luật tỉ lệ** (đo trên số của hồ sơ, có trong `check` và trong test): tay ngắn hơn thân, đầu ngón tay buông tới
  đầu đùi, khuỷu ngang eo, chân dài 0,8–1,1 lần thân, cả người 2,3–2,8 đầu. Bản hồ sơ đầu có tay dài 1,61 so với
  thân 1,36; người dùng chỉ ra, bản 2 của hồ sơ sửa còn 0,91 lần thân.
- Đổi trang phục: `cast.load("sao", outfit="daily")`. Đổi biểu cảm: `ch.pose(emotion="worried")`.

Giới hạn hiện tại: chỉ có góc nhìn thẳng và góc 3/4 về bên phải; ba kiểu thân áo, hai kiểu giày, bốn kiểu đội đầu là mã vẽ sẵn,
hồ sơ trang phục chỉ chọn kiểu và màu chứ chưa tả được hình dáng mới; đoạn phim Giáng Sinh vẫn dùng `char.py` cũ.

### Chuyển động: đi, chạy và đi trong cảnh (`studio/motion.py`)

Hai điểm bị chê ở chuyển động: cứng như trượt giữa các dáng, và nhân vật chưa biết đi, chạy. Trong đoạn phim Giáng
Sinh, nhân vật đổi chỗ bằng cú nhảy và mọi thứ là nội suy giữa các dáng chính. `motion.py` thay cách đó cho việc
di chuyển:

```bash
python gait_test.py keys      # bốn dáng chính của một bước (chạm, xuống, qua, lên) kèm bộ xương
python gait_test.py           # hai chu kỳ lặp: đi 12 khung mỗi bước, chạy 6 khung mỗi bước
python gait_test.py scene     # cảnh thử 8 giây: đứng, lấy đà, đi, tăng tốc thành chạy, hãm, dừng, vẫy tay
```

- **Bước sinh từ pha.** Mỗi bàn chân có một pha trong vòng: phần đầu là trụ (gót chạm, bàn chân áp đất, gót nhấc,
  mũi đạp), phần còn lại là vung. Thân tiến đúng bằng tốc độ bàn chân trụ lùi. Số liệu lấy từ playbook
  `walk-cycle-contacts-to-loop` trong memory; số đã dùng được ghi ngược lại vào playbook đó.
- **Chân khoá trong cảnh** (`motion.travel`): bàn chân nhớ chỗ nó đặt xuống và ở yên đó tới lúc nhấc, kể cả khi
  nhân vật đang tăng tốc hay đổi từ đi sang chạy. Dừng lại thì chân sau bước thêm một bước ngắn về dưới thân.
- **Sức nặng.** Thân chúi khi tăng tốc và ngả ra sau khi hãm (theo gia tốc), gối nhún theo; trước khi đi có nhịp
  lấy đà, sau khi dừng có nhịp nhún. Cánh tay trễ sau chân 1,5 khung, cẳng tay trễ thêm 2 khung; khi vẫy, đầu
  quay trước, cánh tay theo sau, cẳng tay sau nữa.
- **Bước chạy, bản 2.** Bản đầu (8 khung mỗi bước) bị chê: chân sai, máy móc, chậm. Bản 2 chạy 6 khung mỗi bước
  và nhanh hơn khoảng 1,5 lần; hông nén nhanh lúc chạm đất rồi bay theo đường parabol thay cho sóng sin đều; gót
  đá cao ra sau, gối đưa lên trước, chân trước vươn tới; bàn chân rời đất và chạm đất không còn bước nhảy vận
  tốc; đuôi tóc và gấu váy trễ theo thân (`motion.soften`).
- **Phép đo** (`motion.foot_slide`, có trong test): mắt cá của chân trụ xê dịch bao nhiêu trong một lần trụ. Chu
  kỳ đi 0,000, chu kỳ chạy 0,001, cảnh thử 0,000 đơn vị (bàn chân dài khoảng 0,7). Độ dài xương không đổi.

Chưa có: xoay hông và ngực, đi về phía trái hoặc quay người lại, nhảy, mang vác. Chưa ai xem clip khi đang phát: tôi chỉ soát từng khung và số đo.

### Phim ngắn "Chiếc khăn ấm" (`studio/short.py`)

Đích của mục tiêu: một phim demo 30–60 giây có cốt truyện nhẹ, cùng một nhân vật qua mọi cảnh. Kịch bản ở
`studio/short_script.md`: đêm Giáng Sinh, Sao gặp một người tuyết đang run dưới cột đèn và quàng cho nó chiếc khăn
của mình. 36 giây, 9 cảnh, dọc 9:16, không lời.

```bash
python short.py still 500 [--draft]     # một khung bất kỳ
python short.py board                   # bảng phân cảnh: một khung chính mỗi cảnh, render từ đúng mã phim
python short.py render --draft          # bản nháp 540x960 để duyệt nhịp và diễn xuất
python short.py render                  # bản nét 1080x1920; tự chia đoạn 96 khung, mỗi đoạn một tiến trình
```

- **Nhân vật** lấy từ hồ sơ: Sao mặc `winter`, từ cảnh 6 đổi sang `winter_noscarf` (cùng bộ, cổ để trống); người
  tuyết là hồ sơ đạo cụ `memory/cast/props/snowman.json` với các trạng thái gọi bằng số (buồn ↔ vui, run, có khăn).
- **Diễn xuất**: đi và chạy bằng `motion.travel`; hành động tay (đưa tay lên khăn, thắt khăn, chắp tay, vẫy) đặt
  bằng điểm đích của bàn tay rồi giải ngược ra góc khuỷu, xương không đổi dài; biểu cảm pha dần giữa các bộ tham số
  trong `emotions.json` và đi kèm chớp mắt.
- **Tay ở góc nhìn 3/4** (sửa sau khi người dùng chỉ ra lỗi hai cánh tay ở bản nháp đầu): tay xa luôn vẽ sau thân,
  tay gần vẽ sau khăn và sau đầu (`near_mid`), bàn tay đặt bằng điểm đích (`reach`, khuỷu chúc xuống), tay giơ cao thì
  dang ra ngoài vành tóc. Lúc tháo khăn, chiếc khăn rời cổ thành một dải mềm bị bàn tay kéo đi (các đốt giữ nguyên
  độ dài). `python short.py review a b bước` render các khung với máy bám sát nhân vật để soát tay chân ở cỡ lớn.
- **Đổ bóng** (sửa sau khi người dùng chỉ ra lỗi shading ở bản nháp; giữ kiểu mảng bóng phẳng mép sắc):
  - Một nguồn sáng cho mỗi chỗ đứng, tính từ vị trí thật của bóng đèn (`SceneLight(x, y)`): mức pha trăng/đèn theo
    khoảng cách tới cột đèn, hướng đèn là hướng từ nhân vật tới bóng đèn. Đứng bên trái cột đèn thì bóng nằm bên
    trái, chạy qua cột đèn thì bóng đổi bên; người tuyết đứng sát cột nên đèn rọi dốc hơn.
  - Ánh trăng gần trung tính và hơi chếch từ phía trước: nhân một màu xanh đậm vào da cam sẽ ra xám, và hướng sáng
    quá ngang làm bóng phủ gần nửa mặt. Da trong bóng trăng vẫn phải là màu da. Tuyết có màu bóng riêng (xanh trời đêm).
  - Bóng đổ giữa các bộ phận là dải mảnh ôm theo vật chắn: khe hở chiều sâu nhỏ (`cast.GAPS`: tay–thân 0,045,
    cằm–ngực 0,08, vành mũ–tóc mái 0,045 để tóc mái còn thấy màu tóc). Tay xa nằm sau thân thì nhận bóng của thân. Vật quấn bên ngoài (khăn) không nhận bóng của đầu.
  - Mép bóng trên khối tròn (`char.terminator`): khối dẹt hơn quả cầu (khuôn mặt) coi như được chiếu thẳng hơn, nên
    thành phần ngang của tia sáng phải giảm cùng lúc; trước đây chỉ tăng thành phần thẳng, mảng bóng trên má luôn
    rộng hơn một phần ba bán kính. Nay bóng trên mặt là một dải mảnh dọc hàm phía khuất.
  - Bóng trên tuyết (`shadow_on_snow`) chiếu theo từng nguồn: trăng (ở trên trái, phía sau cảnh) cho bóng ngả sang
    phải và về phía máy quay, đủ sâu để còn nhận ra hình đầu và thân; đèn là nguồn điểm nên bóng ngả ra xa cột đèn
    và về phía máy quay; ngoài quầng đèn chỉ có bóng trăng, trong quầng chỉ có bóng đèn. Thêm một
    bóng tiếp đất nhỏ dưới chân, nhạt dần khi nhảy.
- **Cảnh nền** theo playbook `night-snow-background-depth-planes`: trời, sao, trăng, đồi xa, làng có cửa sổ sáng,
  đồi giữa, mặt tuyết, ụ tuyết tiền cảnh; mỗi lớp trôi theo máy quay với một hệ số riêng (0 tới 1,35). Ba lớp tuyết
  rơi. Sao ấm dần khi tới gần cột đèn (`relight-moon-night-to-warm-lamp`), bóng trên tuyết đổi theo.
- **Máy quay** theo `camera-plan-vertical-short-shot`: mỗi cảnh một cỡ khung chọn theo thứ cần đọc (nơi chốn, cả
  người, nét mặt); cắt thì đổi ít nhất một bậc cỡ cảnh; hướng màn hình giữ nguyên qua mọi chỗ cắt.
- Test (`TestShortFilm`): các cảnh liền nhau, Sao có dáng ở mọi khung cần có, xương không đổi dài trong cả phim,
  trang phục đổi đúng ở khung khăn rời cổ, tay xa không vẽ đè lên thân, dải khăn cầm tay không co giãn, bàn chân không lún dưới mặt tuyết, hướng sáng theo đúng
  vị trí cột đèn, da trong bóng không ngả xám, bóng trên tuyết ngả đúng phía và dính vào chân.

### Nhân vật anime dựng khối và cảnh quay đầu (`studio/anime.py`, `studio/turn.py`)

Nhân vật chibi ở trên là hình 2D có xương: đẹp ở chính diện và một góc 3/4 vẽ riêng, không quay được. Để lên tỉ lệ
anime (6 đầu) và quay đầu thật, phần này dựng nhân vật bằng **khối** rồi chiếu thẳng góc ra khung hình:

```bash
cd cineweave/learn/studio
python turn.py sheet                      # bốn góc nhìn cả người -> out/turn_sheet.png (PIL, không cần Blender)
python turn.py prev 60 96 3 --close       # cận đầu qua đoạn quay nhanh -> out/turn_prev.png
python turn.py still 100 --pass colour    # một khung qua Blender
python turn.py render --pass sketch --jobs 4 --force
python turn.py render --pass colour --jobs 4 --force
```

- **Hồ sơ** `memory/cast/characters/sao_anime.json`: bảng tiết diện sọ, mặt nạ khuôn mặt, mắt mày miệng, chân tóc,
  10 lọn mái, 2 lọn bên, 11 lọn sau, độ dài xương, màu da tóc mắt. Trang phục tách riêng ở
  `outfits/winter_anime.json` (khối áo, vòng khăn, đuôi khăn, màu); `anime.Character("sao_anime", outfit=...)` trộn
  hai file lại. Cả hai nạp vào memory như mọi hồ sơ diễn viên khác.
- **`solid.py`**: khối xếp từ tiết diện (`Loft`), đường bao, phần quay về máy quay, phần khuất sáng, ống thuôn, IK
  hai xương. **`anime.py`**: đầu, mặt, tóc, thân; sinh ra một danh sách hình có thứ tự (`Art`). **`preview.py`**: vẽ
  danh sách đó bằng PIL để soát nhanh, 0,4 giây một khung.
- **Hai bản từ một danh sách**: `turn.py` phát cùng danh sách hình thành bản phác (giấy, nét chì run, nét dựng
  xanh, ranh bóng gạch xanh, ranh mảng sáng đỏ) hoặc bản tô (mảng phẳng, một tông bóng, nét mảnh có màu). Hai bản
  không thể lệch dáng hay lệch nhịp.
- **Cảnh mẫu** (240 khung, 1080x1920): Sao đứng quay lưng trong gió, ngoái lại qua vai, chớp mắt trong lúc quay,
  nhìn máy quay rồi cười nhắm mắt. On twos, riêng khung 60–96 on ones: 139 hình vẽ. Tóc sau và đuôi khăn là chuỗi
  đốt dài cố định đuổi theo đầu bằng lò xo tắt dần.
- **Quy trình và bài học** nằm ở playbook `memory/tier3/anime-25d-rig-sketch-to-colour.md` và skill
  `cineweave/skills/anime-shot/SKILL.md`.
- **Bản 2 (2026-12-26), sau khi học dựng hình, nét và nếp vải**: thân là hai khối (hông, lồng ngực) xoắn được qua
  eo; tay áo hai mép phình lệch (`solid.limb2`); áo có đai, sống lưng, nẹp và khuy, nếp ở khuỷu và nếp ống ở vạt,
  tất cả lưu bằng toạ độ trên bề mặt khối trong hồ sơ trang phục; đuôi khăn là dải vải lật mặt có tua; nét có bề
  dày theo lớp nét (`anime.LW`), theo hướng đèn (`outline_weight`) và thuôn đầu (`stroke_weight`); bản phác đi từng
  nét với ba mức đậm nhạt. So sánh năm khung chính trước/sau: `samples/anime_turn_compare_v2.jpg`. Hai video mẫu
  vẫn là bản đầu, chưa xuất lại.
- **Bản 3b (2026-12-26), sau nhận xét "góc nghiêng mắt, các bộ phận, miệng còn lệch so với kỹ thuật hoạ"**: mặt dựng
  lại theo phép dựng hình. Mày, chân mũi, cằm chia ba phần; khe miệng ở một phần ba mũi–cằm (trước ở chính giữa);
  mắt rộng hơn cao, cách nhau một con mắt (trước cao hơn rộng). Ở góc 3/4: nét mũi là mép khuất của sống mũi, vượt
  đường giữa về phía mặt xa; miệng uốn quanh cung hàm (`face.mouth.wrap`) nên nửa xa ngắn hơn; đỉnh vòm mí dịch theo
  hướng mặt quay và hướng liếc; mày hạ sát mặt (trước nhô 0,05 nên trượt khỏi mắt); sọ có hõm hốc mắt và gò má
  (`head.relief`). So sánh và ảnh đường dựng: `samples/anime_turn_face_construction_v3b.jpg`. Chưa được duyệt.
- **Bản 3d (2026-12-26), mắt và mày**, sau khi người dùng trả lời mặt còn lệch ở mắt và lông mày, kiểu lỗi là "hình vẽ
  chưa đúng": con mắt đổi từ bầu dục hai đầu tù sang hạnh nhân có khoé (`anime.LID_UP`, `LID_LO`), mí trên che một
  phần đỉnh tròng, hàng mi là một nét dày dần có đuôi thay cho ba gai, mí dưới là nét nêm ở phần ba ngoài, lông mày
  mảnh có vòm. Cằm đưa về đường giữa mặt, mặt nạ bộ phận phẳng hơn để mắt xa giữ khoảng 0,7 bề ngang mắt gần.
  So sánh: `samples/anime_turn_eyes_v3d.jpg`. Chưa được duyệt.
- **Bản 3e (2026-12-26), mắt lần hai**, sau khi người dùng xem bản 3d và trả lời "Mắt vẫn chưa đúng": mắt đổi từ kiểu
  moe truyền hình (cao gần bằng ngang, tròng bầu dục đứng) sang tỉ lệ anime điện ảnh: khe mắt cao 0,57 bề ngang, hai mắt
  cách nhau một con mắt, tròng tròn chiếm 60% bề ngang và giữ tròn trên khung khi mắt nhìn vào máy quay
  (`iris_aspect`, `GAZE_DEG`), nét mi đậm có đuôi nhọn, hai đốm sáng. Sửa lỗi vành tròng là hình có lỗ làm tối cả tròng.
  So sánh: `samples/anime_turn_eyes_v3e.jpg`. Chưa được duyệt.
- **Soát chuyển động cả cảnh (2026-12-26)**: người dùng chọn xem xét chuyển động cả cảnh. Tìm thấy và sửa một chỗ
  nhảy lớp: giữa khung 77 và 78 cẳng tay và găng bên xa (hai tay chắp sau lưng) nhảy ra sau thân trong một khung; giờ
  cẳng tay được cắt tại mặt phẳng trục thân nên khuất dần. Từ khung 73 trở đi găng bên xa còn ló một phần sau găng bên
  gần (trước đây biến mất hẳn). Ba video mẫu đã xuất lại (không có khung nhảy); bảng trước và sau:
  `samples/anime_turn_motion_v7.jpg`. Người dùng trả lời "Chuyển động đúng rồi": chuyển động cả cảnh đã được nhận.
  Lời đăng (tiêu đề, hook, mô tả, thẻ): `POST` trong `studio/turn.py`, bản in ở `samples/anime_turn_post.md`.
- **Bản hoàn thiện, lớp thứ ba (2026-12-27)**: người dùng chọn "Đi nét sạch, hoàn thiện". `python turn.py render --pass
  refine` giữ nguyên hình vẽ và chuyển động đã duyệt, chỉ đổi nét và bóng: nét bao mang màu của từng chất liệu và mảnh
  hơn; bóng đổ của khăn, tóc, mặt, găng lên chất liệu nằm sau nó (đúng màu bóng của hồ sơ); một tầng bóng sâu sát mép
  vật che; hết viền nhạt quanh cả người. Mẫu: `samples/anime_turn_refine.mp4`, bảng so sánh
  `samples/anime_turn_refine_v8.jpg`, bản quét phác sang hoàn thiện `samples/anime_turn_sketch_wipe_refine.mp4`.
  Người dùng trả lời "Bản hoàn thiện đạt": bản hoàn thiện đã được nhận. Lời đăng trong `samples/anime_turn_post.md`
  dùng cho bản quét phác sang hoàn thiện.
- **Cảnh anime thứ hai: vẫy tay chào, chiều tối đèn ấm (2026-12-27)**: người dùng chọn hành động "Vẫy tay chào", 10
  giây, bối cảnh "Chiều tối đèn ấm", chỉ xuất bản hoàn thiện. `studio/greet.py` dùng lại máy của `turn.py` (nạp một bản
  riêng, cảnh turn không đổi): Sao đứng chờ nhìn sang trái, mắt liếc rồi đầu quay, tay bên gần vung từ sau lưng lên và
  vẫy năm nhịp, mắt cười, rồi lắng. Mới trong mã: tay đặt riêng và lớp vẽ tay giơ lên (`anime.POSE["arms"]`), bộ màu
  theo cảnh và phông chiều tối có đèn (`finish.scene_palette`, `finish.DUSK`, `paint_world_dusk`). Mẫu (bản 2):
  `samples/anime_greet_refine_60fps.mp4`, `samples/anime_greet_frames.jpg`.
  **Bản đầu bị trả lại (2026-12-28)**: "hơi giả, đổ bóng không khớp thực tế". Nguyên nhân tìm ra: đèn trong phông nằm
  sau lưng nhưng hình vẽ được chiếu từ phía máy quay và sáng đều như ban ngày. Bản 2: đèn lồng nhìn thấy được ở góc
  trên bên trái là đèn chính, sáng giảm theo khoảng cách, bóng đổ về phải và xuống dưới, đèn sau lưng chỉ cho viền
  (`finish.DUSK_LAMP`, `GREET_LOOK=lamp`). Bảng so: `samples/anime_greet_light_v2.jpg`. Cũng từ ngày này cảnh xuất
  được ở 60 khung/giây (`--fps 60`): `samples/anime_greet_refine_60fps.mp4`.
  **Bản 2 cũng chưa đạt (2026-12-28)**: "người vẫn không giống người lắm"; trên thẻ hỏi người dùng chọn cả bốn vùng (cổ
  và khăn, vai và thân, tay và bàn tay, mặt và tóc) và "tỉ lệ thực hơn". Bản 3 (mới có khung tĩnh): hồ sơ `sao_film` +
  `winter_film`, đầu 0,84 (khoảng 7 đầu), vai liền thân, đai vai nhấc khi giơ tay, khăn dẹt lộ cổ có đầu khăn rủ trước
  ngực. Bản 4 (sau khi tự soi từng vùng bằng `studio/review.py`): đầu khăn chui ra từ dưới một nếp quấn thay cho cục
  nút tròn, bỏ mảng bóng lạc trên bắp tay, thêm nếp kéo từ nách tay giơ. Bản 5: khuỷu tay có góc (`elbow_point`),
  cẳng tay đầy hơn ở gần khuỷu. Tự soi bản 5: cổ-khăn, vai-thân, tay, ánh sáng đạt; mặt-tóc để "chưa rõ" cho người
  duyệt quyết (mới chỉ thu nhỏ theo đầu). Người dùng trả lời "Sửa mặt và tóc" (không nói thêm sai ở đâu). Bản 6 (khoá
  `face.film` và `body.neck_light` của `sao_film`): bóng tóc mái thành dải hẹp ôm mép mái thay cho các tam giác to trên
  trán; đường bao tóc có túm tóc lệch nhau thay cho vòm trơn như mũ; mảng bóng bên mũi nhỏ lại và thêm mặt dưới mũi; cổ
  có bên sáng phía đèn, dải bóng khối bên khuất và bóng cằm cong theo hàm thay cho tô bóng kín. Mắt và tỉ lệ mặt giữ
  nguyên kiểu đã duyệt. Bảng so: `samples/anime_greet_face_v6.jpg` (trước/sau). Còn yếu: mảng bóng mũi vẫn phẳng, tóc
  hai bên còn ít lọn. **Bản 6 chưa đạt**: "tỉ lệ cổ quá dài nối đầu và thân". Đo lại: từ cằm xuống đỉnh vai là 0,50 đầu
  (người thật khoảng 1/3 đầu) mà bảng chuẩn không có số đo này nên vòng tự soi cho qua. Bản 7: `chin_y` 5,0 → 4,87 (cằm
  xuống đỉnh vai 0,34 đầu, người còn 6,8 đầu), `neck_r` 0,125 → 0,132, vòng khăn dẹt lại (đỉnh 4,94 → 4,795) cho cổ vẫn
  lộ; bảng chuẩn thêm số đo `chin_to_shoulder_top_heads` [0,25–0,40] và siết `shoulder_top_below_crown_heads` còn
  [1,2–1,42]. Bảng so: `samples/anime_greet_neck_v7.jpg` (trước/sau), `samples/anime_greet_figure_v7.jpg` (hai khung cỡ
  đầy đủ). Người dùng cho xuất video từ khung tĩnh bản 7 ("Xuất video 60 fps"): `samples/anime_greet_refine_60fps.mp4` giờ là
  bản 7 (600 khung, 1080×1920, 60 khung/giây, xuất 58 phút trên 4 nhân; quét sai khác khung kề nhau không có khung nhảy;
  soi sáu khung chuyển động ở cỡ gốc). **Video bản 7 chưa đạt**: "đưa cho gemini hay chatgpt đánh giá là biết bị sai lỗi vẽ
  cơ bản đến như nào". Một người chấm độc lập (phiên phụ chỉ thấy bốn khung, liệt kê lỗi trước) nêu 21 lỗi:
  `samples/anime_greet_v7_critic_report.md`; hai bảng hình và câu hỏi cho người chấm ngoài: `samples/anime_greet_v7_critic_*`.
  Bản 8 (khung tĩnh, đợt sửa đầu, CHƯA phải bản để duyệt): thân nghiêng theo tay giơ (`roll` trong `greet.py`), khăn là ống có
  miệng và thành sau gáy (`scarf_open`), bỏ nửa đĩa sẫm ở nách (`no_root_disc`), bóng đai theo ranh sáng tối của thân
  (`belt_same_dark`), cổ thuôn (`neck_top`), bóng mũi hình nêm, viền sáng chỉ ở phía đèn lồng. Bản 9 và 10 (sau khi người
  dùng bảo "Sửa tiếp danh sách"): tay áo thuôn (`arm_r`), thân ngả về máy quay để đai và gấu áo thành cung (`LEAN0` trong
  `greet.py`), nếp dồn quanh đai (`belt_gathers`), nếp khuỷu dài ngắn khác nhau (`fold_film`), đuôi khăn rủ yên (`tail_flip`,
  `tail_wave`), cằm hạ khi mở miệng (`face.film.jaw_drop`), mi mắt nhắm dày (`eye.lash_closed`), mày thả lỏng khi cười
  (`brow_tilt`), găng trơn (`mitt.plain`). Số đo cổ lộ ra nay tính tới mép TRƯỚC của khăn và có cả cận trên. Bảng so:
  `samples/anime_greet_v17_progress.jpg` (bản 15 so với 17). Người chấm độc lập chấm lại bản 10 và VẪN đánh trượt (25 lỗi,
  `samples/anime_greet_v10_critic_report.md`); bản 11 sửa thêm đai (`belt_front_band`), sọc khăn, cổ găng, hàm, mắt nhắm.
  Lỗi nặng còn lại là lỗi của cách dựng: khuỷu là hai ống chồng nhau, khăn là vòng cộng dải rời, tóc ghim vào vai, mặt 3/4
  phẳng. Người dùng chọn "Sửa tiếp từng mục"; bản 12 và 13: khuỷu liền khi cẳng tay vòng ra sau thân (`elbow_through`), nếp
  nách (`armpit_line`), nếp khuỷu toả từ điểm gập, khe sẫm của mái chỉ ở gần ngọn (`face.film.bang_dark_from`), khuy và khoá
  có chi tiết (`button_detail`, `buckle_prong`), một đầu khăn, bóng cổ lượn cong (`neck_round`), mép bóng đổ mềm
  (`cast_edge` trong `finish.DUSK_LAMP`). Lần chấm độc lập thứ ba trên bản 13 vẫn trượt chuẩn điện ảnh (21 lỗi,
  `samples/anime_greet_v13_critic_report.md`), nhận định nhích lên "dựng hình sạch cỡ TV, mặt nhìn thẳng ổn". Hai bảng hình
  và câu hỏi cho người chấm ngoài: `samples/anime_greet_v17_critic_*`, `samples/anime_greet_critic_prompt.md`. Người dùng chọn
  "Tay giơ và khăn"; bản 14: vòng khăn thu còn 0,76 bề ngang để ôm cổ (lộ dốc vai), đường ráp vai vẽ trọn cho tay giơ
  (`top_seam`), gió nền của `greet.gust` hạ gần về không để đuôi khăn và tóc rủ theo trọng lực, đuôi khăn chuyển sang bên
  kia ngực. Người chấm độc lập lần bốn vẫn đánh trượt bản 14 (25 mục, lần đầu không còn mục mức 3:
  `samples/anime_greet_v14_critic_report.md`). Bản 15 sửa ba mục của nhóm này: sống đuôi khăn làm mượt để sọc song song mép
  tua (`tail_smooth`), dải túm lại ở gốc (`tail_gather`), tua rủ thẳng (`tail_fringe_plumb`), khuỷu là góc ghép
  (`elbow_mitre`), giấu tóc dưới nách tay giơ (`hair_clear_armpit`); Người dùng chọn tiếp "Khung nghiêng và tóc"; bản 16: hai trục vành tai
  trực giao (`head.ear.tuck`, `lean`), đỉnh tai dưới tóc, tai hẹp chỉ một nét, viền sáng tóc chỉ ở mép quay về đèn
  (`finish.DUSK_LAMP.rims`), tóc sau trong đường bao vai xa (`hair_in_far_shoulder`), bóng cằm cong khi đầu quay.
  Người chấm độc lập lần năm VẪN đánh trượt bản 16 (25 mục, lại có một mục mức 3: vai tay giơ như quả cầu;
  `samples/anime_greet_v16_critic_report.md`); ba mục là do chính các sửa đổi của bản 14-15 gây ra. Bản 17 gỡ ba mục đó:
  bỏ cung ráp vai trọn vòng (`top_seam` tắt), bo góc khuỷu (`elbow_round`), sọc khăn vuông góc mép dải tại chỗ
  (`tail_wave` 0). Bản 17 chưa được chấm lại. Năm lần chấm đều trượt: sửa từng mục không làm đổi nhận định chung.
  Video trong `samples/` vẫn là bản 7.
  Người dùng chọn "Dựng lại tay khăn tóc" (dựng lại cách dựng, thôi sửa từng mục). Bản 18: ống tay áo MỘT mảnh (`sleeve2`:
  dốc vai nối lên chân cổ, khuỷu bo có khối, nếp chồng ở mặt trong khuỷu, vải võng phía quay xuống đất, cổ tay áo rộng hơn);
  khăn quấn hai lớp (`scarf_turn`), nút là một vòng dải quấn ngang bó khăn (`scarf_knot.shape = band`), hai đầu khăn dài
  ngắn khác nhau, mép trên vòng khăn ôm cổ; tóc có BÓNG KHỐI (`hair.form_shadow`): một ranh sáng-tối liền chạy qua vỏ tóc
  và các lọn, tóc rủ ở phía khuất đèn mang tông bóng, màu bóng tóc trong cảnh chiều tối ấm và sáng hơn (không còn gần đen),
  tóc sau gáy ở phía vai xa rủ chéo vào khăn. Hình: `samples/anime_greet_v18_progress.jpg` (bản 17 so với 18),
  `samples/anime_greet_v18_critic_*`. Người chấm độc lập lần sáu VẪN đánh trượt bản 18 (20 mục, sáu mục mức 3:
  `samples/anime_greet_v18_critic_report.md`); hai mục mức 3 là do chính bản dựng lại sinh ra (bóng khối của tóc đọc thành
  tóc hai màu có ranh bậc thang, dốc vai của ống tay đọc thành đường dốc thẳng không có vai). Dựng lại trong cùng bộ khung
  này không đổi được nhận định "các mảng cứng ghép lại". Người dùng CHƯA duyệt bản nào từ 8 đến 18.
  Người dùng chọn hướng "Bạn tìm Anime Yourname và thử xem nét vẽ từ đó". Bản thử một khung (`studio/keydraw.py`, khung 96):
  tóc, khăn, áo, tay là đường viền đặt điểm bằng mắt thay vì do bộ khung sinh ra, cả người ở tông bóng với mảng sáng mỏng ở
  mép quay về đèn; mặt giữ nguyên. Hình: `samples/anime_greet_keydraw_compare.jpg` (bản 18 so với bản thử),
  `samples/anime_greet_keydraw_f96.jpg`. Ba người chấm độc lập vẫn đánh trượt ở mức chiếu rạp, xếp mức truyền hình thường
  (`samples/anime_greet_keydraw_critic_report.md`). Người dùng CHƯA duyệt; chỉ có một khung, chưa có chuyển động.
  Người dùng chọn "Theo nét bản B". Bản B2 (cùng khung): thân có đường cong (sườn phải giãn, hông trụ nhô trái, đai nghiêng),
  tay giơ có mỏm vai, nách và khuỷu tù, tóc chia lọn gãy qua vai, bóng tiếp xúc của tóc, khăn, đai. Hình:
  `samples/anime_greet_keydraw_compare_v2.jpg`, `samples/anime_greet_keydraw_f96_v2.jpg`. Người dùng BÁC bản B2: "gớm chết này mà đòi pair với yourname à. Vẽ lại sketch
  trc đã". Bỏ màu, quay về phác chì: `studio/sketch.py` vẽ lại cả người từ đầu (chì xanh dựng khối, chì đen đi nét), hình
  `samples/anime_greet_sketch_s1.png`. CHƯA duyệt; không lên màu, không chuyển động khi phác chưa được duyệt.
  Người dùng bác tiếp tỉ lệ mặt của phác ("vẫn gớm chết cái tỉ lệ mặt"). `studio/sketch_face.py` dựng mặt trên một khối quay
  thật; bảng bốn tỉ lệ để chọn: `samples/anime_greet_sketch_faces_abcd.png` (A gần tỉ lệ 3f đã duyệt). Bị bác.
- **Làm từ hình có sẵn** (`studio/cutout.py`): người dùng gửi một hình Sao; mã cắt năm lớp, uốn mềm, chớp mắt, đặt vào phố chiều tối.
  Hình nguồn để ở `cache/refs/sao_wave.png` (kho này công khai: hình và khung phim KHÔNG đưa lên git). Đoạn thử 4 giây được đi tiếp;
  bản 10 giây (`cutout.py film out.mp4 10`) CHƯA duyệt.
- `studio/cutout34.py`: cùng cách làm cho Sao góc 3/4 (hình sửa từ hình gốc, để ở `cache/refs/sao_34.png`, không ở trong git), đứng đón gió 6 giây. ĐÃ duyệt (2026-12-30); lời đăng ở `samples/sao_wind_post.md`.
- **Tự soi** (`studio/review.py` + bảng chuẩn `memory/cast/style_spec.json`): đo tỉ lệ theo đầu, cắt từng vùng ở cỡ gốc,
  ghi phán quyết từng vùng; `close` không cho qua khi còn vùng chưa soi. Nhật ký duyệt: `memory/reviews.jsonl`. Skill:
  `cineweave/skills/self-review/SKILL.md`.
- **Khoá học người dùng gửi ngày 2026-12-28**: xem `courses` trong `sources.json` (cái gì đọc được, cái gì không) và năm
  ghi chú `notes/doc-agent-*`, `doc-gp-rigging-bones-scripting`, `doc-vector-rig-state-machine-code-video`,
  `doc-drawabox-construction-style-spec` (ghi chú cuối KHÔNG lấy từ drawabox.com: trang từ chối trình đọc).
- **Đoạn quay đầu (2026-12-26)**: người dùng chọn sửa đoạn quay đầu. Khung 70–76: cục da tròn lơ lửng dưới tai đã hết,
  da dưới tai liền từ hàm xuống cổ (chân tóc sau tai giữ ngang dái tai, phần lấp khe tóc không còn bắc cầu trên da;
  hồ sơ nhân vật lên bản 10). Khung 78: mắt mở nửa chừng trông như lườm, giờ mày nhấc trước và mí mở trong hai khung.
  Ba video mẫu và hai bảng khung đã xuất lại (240 khung mỗi lớp, không có khung nhảy); bảng trước và sau:
  `samples/anime_turn_headturn_v6.jpg`. Còn lại: một bậc nhỏ trên đường bao tóc bên trái ở khung 66–75 (có từ trước).
  Người dùng trả lời "Quay đầu đúng rồi": đoạn quay đầu đã được nhận; chuyển động của cả cảnh thì chưa được xét.
  Chưa sửa: khối sọ phía sau-dưới vẫn là một mặt chéo từ chẩm tới cằm (không có góc hàm và gáy riêng),
  tóc che nên không thấy.
- **Găng tay và tay áo (2026-12-26)**: người dùng chọn sửa tay và quần áo. Găng tay thành thân tròn có vòm đầu găng và
  múi ngón cái ngắn (trước là khối hộp với ngón cái dài như ngón tay đang chỉ); dải bóng dọc tay áo thuôn ở vai, khuỷu,
  cổ tay (`solid.tube_dark(taper=...)`, trước bị cắt vuông thành miếng chữ nhật). Thân áo, đai, khăn chưa đổi. Đã xuất
  lại ba video. Người dùng xem bảng trước/sau `samples/anime_turn_hands_v5.jpg` và hai video rồi trả lời "Tay áo đúng rồi":
  tay và quần áo của bản này đã được duyệt (cả cảnh và chuyển động thì chưa).
- **Tai và tóc (2026-12-26)**: người dùng chọn sửa tai và tóc. Thêm tai (`head.ear`, `ear_shapes`, `draw_ear`): tóc vén
  sau tai nên tai bên gần thấy được khi nhìn ngang và 3/4, nhìn từ sau thì tóc che. Thêm xoáy tóc (`hair.crown`,
  `_crown`) với các nét chia lọn toả ra, dải bóng lọn sau bắt đầu cao hơn. Đã xuất lại `anime_turn_film.mp4`,
  `anime_turn_sketch.mp4` và `anime_turn_sketch_wipe_film.mp4`. Chưa làm: sợi tóc vắt qua đỉnh vành tai, bóng tai đổ
  lên tóc, mảng bóng lớn cho tóc sau đầu (hai cách thử đều xấu, đã bỏ). Người dùng xem bốn khung cận đầu và hai
  video rồi trả lời "Tai tóc đúng rồi": tai và tóc của bản này đã được duyệt (bàn tay, quần áo, cả cảnh thì chưa).
- **Video 10 giây lớp phim (2026-12-26)**: người dùng chọn phương án A (tỉ lệ bản 3f) trên bảng bốn phương án rồi yêu cầu xuất
  video. `samples/anime_turn_film.mp4` (240 khung, 1080x1920, 24 hình/giây), bảng 24 khung `samples/anime_turn_film_frames.jpg`.
  Hai lỗi tìm ra khi soát trước và sau khi xuất, đã sửa: gai dài ở đuôi khăn (khung 1 và 5) và mẩu da nhọn sau hàm lộ dưới chân
  tóc (khung 76-77). Bản phác `samples/anime_turn_sketch.mp4` cũng đã xuất lại với nhân vật mới
  (bảng khung `samples/anime_turn_sketch_frames.jpg`); lớp phác được sửa cho khớp mắt mới: lông mày tô chì đặc, tròng mắt
  đánh chì nhạt, bỏ viền các lớp tô trong tròng. `anime_turn_colour.mp4` vẫn là nhân vật cũ. Chưa được duyệt.
  Bản ghép phác và màu `samples/anime_turn_sketch_wipe_film.mp4` (10 giây): dựng bằng ffmpeg `xfade=wiperight` từ hai thư mục
  khung `studio/out/turn_sketch_frames` và `studio/out/turn_film_frames`, giây 4-6 một đường quét ngang đổi phác thành màu; khung
  màu bắt đầu từ f0097 để hai lớp khớp nhau. Người dùng chọn giữ bản quét này thay cho bản nối tiếp 19,5 giây (đã bỏ khỏi kho);
  hình vẽ trong đó vẫn chưa được duyệt.
- **Bản 3f (2026-12-26), tỉ lệ khuôn mặt**, sau khi người dùng trả lời "mắt đúng nhưng tỉ lệ mặt sai" và chọn "mặt quá
  bè ngang", "nửa dưới mặt quá dài": bề ngang đầu từ 0,80 xuống 0,73 chiều cao đầu, hàm cong dáng trứng, chân mũi và
  miệng hạ xuống (chân mũi tới cằm từ 1,9 xuống 1,4 lần mắt tới chân mũi), mặt trước phẳng hơn để mắt xa nằm trong
  đường bao. So sánh: `samples/anime_turn_face_proportion_v3f.jpg`, `samples/anime_turn_face_construction_v3f.jpg`.
  Chưa được duyệt.
- **Bản 3c (2026-12-26), tóc**: mỗi lọn sau tách thành hai lọn con toả chữ V hai bên ngọn lọn mẹ, dài ngắn khác nhau
  (`anime.lock_children`); dưới mỗi lọn có một lọn trong tông sẫm lộ ra ở khe và ở chân tóc; lọn nằm trên đổ bóng lên
  lọn dưới; mảng tóc đổ bóng lên áo và khăn; lọn mọc từ đầu rời khỏi đầu dần theo từng đốt nên mép tóc không còn bậc.
  So sánh bốn khung: `samples/anime_turn_compare_v3c.jpg`. Chưa được duyệt.
- **Bản 3 (2026-12-26), sau khi học chi tiết mắt–mặt, tóc, bàn tay–cổ–vai, chất liệu và lớp hoàn thiện phim**:
  - Mỗi màu có bốn tông `[nền, bóng, sáng, bóng sâu]` (`anime.tones`); bóng sâu chỉ ở chỗ vừa khuất đèn vừa bị che.
  - Mắt là chồng mảng phẳng: dải bóng mí, đáy tròng sáng hai lớp, vân tròng, quầng con ngươi, viền tròng, ba đốm
    sáng; hàng mi có gai ở đuôi; lông mày là mảng thuôn; bóng mũi, bóng dưới môi, bóng sâu dưới hàm.
  - Tóc: lọn mái mảnh xen lọn rộng, ngọn lọn tách đôi, nét chia sợi theo nhóm, sợi bay lẻ, bóng lọn trên đổ lên
    lọn dưới, vệt sáng là các vệt mảnh dọc sợi thay cho dải zigzag.
  - Găng tay: hộp lòng bàn tay, khối ngón gập ở hàng khớp, ngón cái; bàn tay dài 0,52 (trước là 0,42). Lưng áo nhô
    ở ngang xương bả vai, hõm ở eo.
  - Trang phục: cầu vai, xẻ sau, túi có nắp, đỉa và khoá đai, khuy đai lưng, gân len trên khăn và găng, lông cổ tay
    viền túm; nét trong lòng áo và khăn vẽ bằng màu bóng sâu của mảng.
  - Lớp hoàn thiện kiểu phim: `python turn.py still 120 --pass film --to f120.png`. Grease Pencil render riêng nhân
    vật trên nền trong suốt, `finish.py` ghép bằng numpy lên phông vẽ (trời, mây, núi, thông, tuyết; nhoè theo
    chiều sâu, có thị sai theo máy quay) rồi thêm má hồng nhoè, chuyển sắc tóc, bóng mềm, sáng viền phía mặt trời,
    quầng điểm sáng, tuyết ba lớp, khuếch tán, hạt phim.
  - So sánh bản 2 và bản 3: `samples/anime_turn_compare_v3.jpg`. Video chưa xuất lại.
- **Chưa có**: chân và bàn chân (cảnh cắt từ đùi lên), tai, ngón tay (đang là găng), gấu áo, khối cơ vai, nét tụ mực
  ở góc khuất, nét đứt quãng phía sáng. Tóc chưa đổi sang "khối mẹ sinh lọn con mở chữ V" có lớp tóc trong sẫm;
  bóng chưa là mảng thiết kế có đảo sáng; phông chỉ chịu được khi nhoè; ghép chưa tính trong không gian tuyến tính.
  Đích người dùng nêu là mức anime điện ảnh; bản 3 chưa tới mức đó.

## 4. Cài đặt

```bash
uv venv --python 3.13 .venv
uv pip install bpy yt-dlp numpy pillow scikit-learn sentence-transformers faster-whisper shapely scipy
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
apt-get install -y libegl1 libegl-mesa0 mesa-vulkan-drivers libgles2 ffmpeg   # Blender render Grease Pencil không cần GPU
python -m unittest discover -s tests                             # chạy từ cineweave/learn
```

`memory/index/*.npy` và `*.pt` không commit; `python -m mem3 build && python -m mem3 train` dựng lại.

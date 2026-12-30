# cineweave/learn: học vẽ và diễn hoạt từ video, nhớ bằng memory 3 tầng

> **Vị trí mã sau khi tổ chức lại theo tầng (2026-12-27).** Thư viện: `src/cineweave/animation/` (core, character,
> motion, stage, audio, film). Mỗi phim một tệp trong `films/` ở gốc repo. Công cụ thử: `tools/animation/`. Bộ nhớ ba
> tầng và crawler: `src/cineweave/learning/`. Thư mục này (`cineweave/learn`) giữ dữ liệu: `notes/`, `memory/`,
> `briefs/`, `samples/`, và khung hình dựng ra ở `studio/out/`. Các lệnh cũ ghi bên dưới vẫn chạy nhờ bản chuyển tiếp;
> lệnh mới: `python -m cineweave.animation.film.film <phim> <việc>`, `python -m cineweave.learning.mem3 <việc>`.
> Sơ đồ đầy đủ: `cineweave/docs/architecture.md`.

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
| Video đã xem và ghi chú | **1 / 33**. Sau video đầu, YouTube đòi xác nhận "không phải bot" nên 32 video còn lại chưa tải được |
| Nguồn đã học (`notes/`) | 15 nguồn: 1 video, 3 bộ ghi chú từ sách hướng dẫn Blender (Grease Pencil), 11 bộ từ bài viết trên web (nguyên lý diễn hoạt, dựng hình và tô màu, hiệu ứng, phông nền và chiều sâu, máy quay và bố cục, ánh sáng và bóng, biểu cảm, chu kỳ đi và chạy, nhân vật theo các góc nhìn, kịch bản màu, sức nặng và giãn cách) |
| Memory 3 tầng (`mem3/`, `memory/`) | 1421 mục, 4698 cạnh: 940 quan sát, 32 lần luyện tập, 229 kỹ năng, 174 khái niệm, 22 playbook, 9 hồ sơ asset (nhân vật, trang phục, biểu cảm, bối cảnh, đạo cụ) |
| Thư viện vẽ (`studio/`) | `gpkit.py` (vẽ và render Grease Pencil bằng mã), `char.py` (nhân vật vẽ từ bảng tham số dáng), `xmas.py` (đoạn phim), `checks.py` (đo bố cục trên khung đã render, đo tách sáng tối của bảng màu) |
| Diễn viên (`memory/cast/`, `studio/cast.py`) | Nhân vật Sao lưu thành hồ sơ: tỉ lệ xương, khuôn mặt, tóc cố định; 3 bộ trang phục và 10 biểu cảm gọi theo tên; bộ xương cứng. Bảng mẫu: `samples/cast_sao_outfits.jpg`, `cast_sao_emotions.jpg`, `cast_sao_poses.jpg`. Có thêm góc 3/4 để đi ngang khung. Chưa dùng trong phim |
| Chuyển động (`studio/motion.py`, `studio/gait_test.py`) | Đi và chạy sinh từ pha, bàn chân trụ khoá trên mặt đất; nhân vật tự vào bước, tăng tốc, hãm, dừng. Clip: `samples/motion_scene_test.mp4` (8 giây), `samples/motion_walk_run_cycles.mp4`, bảng dáng chính `samples/motion_gait_keys.jpg`, 12 khung của một vòng chạy `samples/motion_run_12_frames.jpg`. Chưa có đi về phía trái, quay người, nhảy |
| Phim ngắn (`studio/short.py`) | "Chiếc khăn ấm", 36 giây, 9 cảnh: kịch bản `studio/short_script.md`, bảng phân cảnh `samples/short_board.jpg`, bản nháp `samples/short_draft.mp4`, đổ bóng trước và sau khi sửa `samples/short_shading_before_after.jpg`, `samples/short_ground_shadow_before_after.jpg`, cận mặt `samples/short_shading_closeup.jpg`. Bản nét 1080x1920: `samples/short.mp4` |
| Asset, quy trình, skill | Bối cảnh `winter_night` và đạo cụ (`snowman`, `street_lamp`) có hồ sơ trong `memory/cast/`; `studio/sets.py`, `props.py`, `acting.py`; quy trình chung `studio/film.py` và khung mẫu `film_template.py`; skill `cineweave/skills/gp-short-film`; bảng asset `samples/assets_sheet.jpg`, bảng phân cảnh của phim mẫu `samples/film_template_board.jpg` |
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

### Asset, quy trình và skill dùng lại

Sau phim đầu, phần dùng chung được tách khỏi file phim để phim sau chỉ còn viết phần riêng của nó.

| Thứ | Hồ sơ trong memory | Mã | Gọi |
|---|---|---|---|
| Nhân vật, trang phục, biểu cảm | `memory/cast/characters`, `outfits`, `emotions.json` | `studio/cast.py`, `studio/acting.py` | `cast.load("sao", "winter")`, `acting.face(ch, "happy")` |
| Bối cảnh | `memory/cast/sets/winter_night.json` | `studio/sets.py` | `sets.load("winter_night", lamp=(x, y))`, `lamp=None` là không có cột đèn |
| Đạo cụ | `memory/cast/props/snowman.json`, `street_lamp.json` | `studio/props.py` | `props.draw_snowman(pen, props.snowman_state(mood=1), f)` |
| Sân khấu | (dùng hồ sơ bối cảnh) | `film.Stage` trong `studio/film.py` | `st.begin(f, cam)`, `st.prop(...)`, `st.actor(ch, pose)`: tự lo thị sai, tuyết rơi, ánh sáng theo chỗ đứng, bóng tiếp đất và bóng đổ |

```bash
python assets.py list                    # mọi asset và cách gọi
python assets.py sheet                   # bảng hình bối cảnh và đạo cụ -> samples/assets_sheet.jpg
python film.py new <tên>                 # file phim mới từ khung mẫu film_template.py (5 giây, chạy được ngay)
python film.py <tên> all --draft         # kiểm tra -> bảng phân cảnh -> bản nháp -> bảng khung trích từ file mp4
python film.py <tên> render              # bản nét; chạy lại chỉ render đoạn còn thiếu
```

- **Quy trình** (`studio/film.py`): `check`, `still`, `board`, `review`, `render [--draft] [--jobs n]`, `encode`,
  `sheet`, `all`. `short.py` nay chỉ còn danh sách cảnh, diễn xuất, máy quay, chữ và bảng phân cảnh; `python short.py
  <lệnh>` vẫn chạy như trước. Khi tách, 7 khung của phim được render lại và so với khung đã duyệt: sai khác 0 điểm ảnh.
- **Skill** `cineweave/skills/gp-short-film/SKILL.md`: bảng asset, 9 bước từ kịch bản tới bản nét, cách thêm asset,
  và các quy tắc rút từ những lần người dùng trả bài.
- **Playbook** `memory/tier3/short-film-flow-script-to-final.md`: cùng quy trình, nằm trong memory để truy hồi.
- Mới có một bối cảnh và hai đạo cụ. Phim ở bối cảnh khác cần thêm asset trước (cách thêm ghi trong skill).
- Test: bối cảnh và đạo cụ có hồ sơ, file phim không tự vẽ nền hay đạo cụ, quy trình bắt được lỗi nối cảnh.

### Phim thứ hai: đổi trang phục trên màn hình, có nhạc

`studio/gift.py` ("The Christmas Gift", 30 giây, kịch bản `studio/gift_script.md`) dùng lại nhân vật, bối cảnh và
quy trình trên; phần mới:

- **Trang phục `elf`** (`memory/cast/outfits/elf.json`): váy xanh, cổ răng cưa đỏ gắn chuông, thắt lưng khoá vàng, mũ
  chóp nhọn có chuông, tất sọc đỏ trắng, giày mũi cong. `cast.py` thêm các kiểu `elf_hat`, cổ `zigzag`, giày `elf`,
  tất `stripes`, khoá `buckle`; bộ xương và tỷ lệ không đổi. Bảng 5 bộ: `samples/cast_sao_outfits.jpg`.
- **Đổi đồ**: file phim giữ `{khung: (dáng, tên trang phục)}`; đổi ở khung 300, đúng đỉnh chớp sáng che kín người.
- **Đạo cụ `gift`** (`props.draw_gift`): hộp quà mở nắp được, nắp rơi xuống tuyết.
- **Nhạc** (`studio/music.py`): Jingle Bells (phạm vi công cộng) tổng hợp bằng numpy, không tải file nào. 1 phách = 10
  khung nên động tác đặt thẳng theo số khung. File phim có hàm `audio(path)` thì `film.py encode` tự ghép nhạc.
- **Lớp riêng của phim**: `st.extra(tên, độ sâu, glow=...)` và `st.prop(..., layer=...)` cho hiệu ứng, đạo cụ đứng
  trước nhân vật.
- Bản nét `samples/gift.mp4` (1080x1920, 720 khung, 30 giây, có nhạc), bản nháp `samples/gift_draft.mp4` (540x960) và `samples/gift_board.jpg`.
- Bản nét mất khoảng 4 giờ trên máy 4 nhân không GPU (chừng 3 khung/phút). `render` chạy lại sẽ tiếp tục từ khung còn thiếu.

### Phim thứ ba: điệu nhảy lặp vòng, 60 hình/giây

`studio/dance.py` ("Jingle Loop", 38,9 giây, ý tưởng `samples/dance_idea.jpg`) là một vòng nhảy nối liền đầu với cuối.

- **Bản đồ nhịp** `SEGS = [(số phách, số khung mỗi phách)]` dùng chung cho nhạc (`music.jingle_build`) và điệu nhảy:
  chậm 120 bpm, trống chuyển, cao trào 16 ô ở 164 bpm (nửa sau lên một cung), đi xuống, kết rồi quay về đầu.
- **Thời gian tính theo phách**, không theo khung: `beat_frame(b)`, `unit_at(f)`; mỗi phách một dáng khoá (`beat_keys`, 96 dáng),
  làm mượt vòng tròn nên khung cuối nối vào khung đầu. Tuyết, lấp lánh và đuôi vang của nhạc cũng lặp theo vòng.
- **Góc tay giữ trong khoảng cố định** và nội suy thẳng, để tay không quay vòng qua thân khi đổi dáng.
- `dance.py check` soát tay trên mọi khung và bước nhảy ở mối nối vòng lặp.
- Bản nét `samples/dance.mp4` (1080x1920, 2332 khung, 60 hình/giây, có nhạc), bản nháp `samples/dance_draft.mp4`, `samples/dance_board.jpg`.
- Lời đăng (tiêu đề, hook, mô tả, thẻ) khai trong `POST` của file phim; `python dance.py post` soát rồi ghi ra
  `samples/dance_post.md`.
- Bản nét mất khoảng 9 giờ trên máy 4 nhân không GPU. `samples/jingle_loop_render.ipynb` chạy cùng việc này trên Colab,
  lưu khung vào Google Drive để chạy lại thì làm tiếp.

### Bản 2 của việc học: nguồn mở, quy trình mới và ngân hàng ý tưởng

- **Crawler** `tools/crawl.py`: gom hỏi đáp điểm cao qua API chính thức của Stack Exchange thành gói đọc trong
  `cache/crawl/<chủ-đề>/pack.md` (không commit). `python tools/crawl.py pack <chủ-đề> "tag:grease-pencil;animation" ...`.
  YouTube và Reddit chặn truy cập tự động, Blender Artists cấm bot AI trong robots.txt, nên không dùng ba nguồn này.
- **Bảy ghi chú mới** trong `notes/`: ba từ gói hỏi đáp (`doc-qa-*`), bốn từ bài viết (video ngắn, truyện mini và diễn
  không lời, điệu nhảy, thiết kế chibi và ánh sáng).
- **Ba quy trình mới** ở `memory/tier3/` (trạng thái `draft`, chưa thực hành): `shortform-episode-hook-beats-reward`,
  `dance-loop-groove-layers`, `chibi-look-upgrade-pass`.
- **Ngân hàng ý tưởng** `memory/ideas.json`: 12 ý tập phim cho Sao theo bốn khuôn (vòng nhảy, biến hình, gag ba nhịp,
  khoảnh khắc ấm áp); mỗi ý có mở đầu, phần thưởng, thứ cần dựng thêm và quy trình dùng. Ý nào người dùng duyệt thì đổi
  `status` thành `approved`.

### Con rối cắt từ hình có sẵn (2026-12-28)

Khi đã có hình nhân vật ưng ý (tờ mẫu người dùng đưa), không vẽ lại bằng mã nữa: dùng chính hình đó làm tài sản,
cắt thành bộ phận, gắn khung xương rồi cho khung xương tạo ra các khung hình. Không cần Blender.

1. **Hồ sơ cắt** `memory/cast/puppet/<id>.json`: vùng cắt trên hình nguồn (mỗi dáng vẽ sẵn một vùng), đa giác của từng
   bộ phận, các khớp (cổ, vai, khuỷu, cổ tay, hông), thứ tự lớp. Toạ độ tính bằng điểm ảnh của hình gốc. Mỗi bộ phận có
   thể kèm `grow` (loang màu vào phần bị bộ phận khác che; thêm `column` thì kéo thẳng từng cột lên, dùng cho ống chân
   chui dưới gấu váy), `drop` (bỏ màu của vật nằm sau, ví dụ bím tóc sau bàn tay, khe giấy giữa bàn tay và váy),
   `patch` (thay một vùng bằng ảnh lật gương của nửa bên kia, ví dụ vai bên tay giơ lấy lại dáng vai bên tay buông) và
   `mirror_of` (lật gương cả bộ phận để có tay bên kia), `trim` (gọt mép cắt về đúng nét viền) và `feather` (làm mềm mép
   cắt giữa hai mảng cùng màu).
2. **Cắt** `python tools/animation/puppet_build.py <id>`: làm nét hình lên 4 lần (`puppet.clean_upscale`: tách lớp nét
   và lớp mảng màu, phóng mềm màu và siết sắc mặt nạ, nền giấy thành trong suốt), cắt bộ phận, ghi gói PNG vào
   `cache/puppet/<id>/` (không commit vì là hình lấy từ tờ mẫu) và một tờ xem nhanh các bộ phận. Hồ sơ mới nên đặt
   `"upscale": "smooth"` (`puppet.smooth_upscale`): viền ngoài đi đúng chỗ mực phủ nửa điểm ảnh nên trơn, nét mảnh như
   đường may trên mũ không đứt; khi đó không cần `soft`. Cô bé hai bím vẫn dùng cách cũ vì bản đó đã duyệt.
3. **Dựng tư thế** `cineweave.animation.character.puppet.Puppet(pack).render(pose)`: tư thế là dict gồm dời/co giãn cả
   người, nghiêng thân, nghiêng đầu, hai tay, mỗi chân góc xoay và độ nhấc; đổi `body_art` để dùng thân vẽ sẵn dáng
   khác (chống hông). **Cánh tay** có `swing` từ 0 (buông như hình vẽ) tới 1 (giơ như hình vẽ), cộng góc thêm ở vai,
   khuỷu, cổ tay. Ống tay áo là một dải mềm neo ở hai điểm cố định trên thân (cổ áo và nách), nằm SAU thân áo, và được
   nắn dần giữa hai hình vẽ; đường nách thuộc về thân áo. Nhờ vậy gốc tay luôn được thân che và nách không đổi chỗ khi
   tay đưa lên. Hồ sơ ghi hai mép ống tay (`arms.down`, `arms.up`: `outer`, `inner`, mỗi mép hai đoạn nối nhau ở đường
   may cổ tay); bàn tay là miếng cứng gắn vào cổ tay áo.
   Hai hình vẽ gốc thường vẽ tay to nhỏ khác nhau (cô bé: tay buông dày 26 điểm, tay giơ dày 40, bàn tay xoè to gấp đôi
   bàn tay khép), nên `arm_shape` ép tay về một cỡ ở mọi góc: `width` bề dày, `reach` độ dài từ vai, `hand` cỡ từng bàn
   tay, `push` nới mép ngoài lúc buông. Phần dày thêm của tay buông nằm khuất sau thân áo. Động tác nào đưa tay qua
   ngang vai thì đặt `palm="up"` để giữ một bàn tay suốt vòng: đổi từ bàn tay khép sang xoè giữa chừng cũng bị nhìn
   thành "dưới nhỏ, trên to". `soft` khoanh chi tiết nhỏ hơn nét viền (kẽ ngón tay) để phóng thẳng, không bị dính mực.
   **Quần**: ống quần nằm trong bộ phận chân; `leg_soft: [y0, y1]` cho ống uốn dần từ đũng (đứng yên) xuống tới y1
   (xoay trọn góc), nên dang chân không rách đũng. Bộ phận `pelvis` che đường giáp giữa hai chân, đi theo chân chứ không
   theo thân áo. `leg_knee: [y0, y1]` cho cạp quần hạ theo thân áo khi khuỵu, chân co ngắn và gối mở ra, bàn chân đứng
   yên. Váy thì không cần: chân xoay dưới gấu váy. `swing_top` (0..1) chặn tay giơ thấp hơn hình vẽ một chút để ngón
   cái không đè lên tai.
4. **Động tác** `cineweave.animation.motion.puppet_actions.ACTIONS`: mỗi động tác là hàm pha 0..1 -> tư thế, lặp vòng
   được (đứng thở, vẫy tay, nhảy reo, chống hông). Thêm động tác = thêm một hàm, viết bằng sóng hoặc `flow()` (đường cong liền qua các mốc,
   không khựng ở mốc nào) và xem ở 60 khung/giây (`FPS`). `EXTRA` giữ động tác thử nghiệm, chỉ
   xuất khi gọi `--only <tên>`: hiện có `walk` (bước tại chỗ), chưa đạt vì hình nhìn thẳng không cho thấy đầu gối.
   **Chuyển động theo sau** `cineweave.animation.motion.follow`: 60 khung/giây mà vẫn cứng là vì mọi thứ dính liền nhau và đi cùng một lúc.
   Lớp này đặt lên mọi động tác của mọi nhân vật: vai đi trước, khuỷu trễ hơn, bàn tay trễ nhất (`LAG`); tóc, váy, dây áo, bông tai, tai và đuôi thú
   lay như con lắc rồi lắng; ngực nhún theo cú đáp. Phần nào mềm thì ghi ở `"sway"` trong hồ sơ: lọn (`at` gốc, `tip` ngọn, `poly` vùng) hoặc váy
   (`rows` từ cạp tới gấu), `hz` nhịp lay, `damp` độ tắt. `perform()` nối nhiều động tác thành một màn liền (`SHOW` là màn 12 giây để kiểm);
   bàn tay đổi hình lúc nối thì năm ngón có xương (`character/hands.py: BONES, KID_BONES, between`) đi từ hình này sang hình kia. Trộn thẳng hai viền thì
   ngón chảy thành một cục rồi mọc lại; luật `doi_tay_van_dem_duoc_ngon` đếm ngón ở từng khung để bắt lỗi đó. Con vật đổi tư thế thì từng chân
   nhấc lên bước tới chỗ mới (`motion/tread.py`: chân bước xong mông mới hạ), và mọi mảng chỉ có ở dáng ngồi (bụng xệ) phải dính liền với thân ở cả các khung giữa (`pet._sag`).
5. **Xuất** `python tools/animation/puppet_actions.py <id> [--fps 60] [--height 640]`: mỗi động tác một dải khung hình
   nền trong suốt kèm tệp `.json` (số khung, cỡ, tốc độ), cộng `preview.mp4/.gif` và `poses.jpg` trong
   `studio/out/puppet/<id>/`.

Bài học từ bản đầu (người dùng không duyệt): xoay cứng cả miếng tay quanh vai rồi đổi sang hình tay giơ làm khe nách
khoét nhọn lên tận vai, sau đó nhảy sang nách rộng của hình giơ. Tay phải đi liền một mạch qua các dáng giữa, và chỗ nối
phải nằm dưới thân áo.

Nhân vật gốc: `be_hai_bim` (cô bé hai bím), `cau_be_toc_roi`, `cau_be_doi_mu`, cả ba trong một tờ mẫu và vẽ trên cùng một
khung người, nên hai hồ sơ sau suy từ hồ sơ đầu: đo độ lệch giữa hai hình bằng cách khớp nét, dời đường cắt, cho từng điểm
bám vào mép nét gần nhất, rồi chỉ vẽ tay phần khác nhau (gấu áo, quần, mũ trùm, tóc). Giới hạn hiện tại: mặt là một khối (chưa chớp mắt, chưa
đổi khẩu hình), chưa có dáng nghiêng hay quay lưng (tờ mẫu chỉ có dáng nhìn thẳng) nên chưa có bước đi thật; tóc và váy
chưa đung đưa trễ theo người. Bàn tay chỉ có hai hình (khép, xoè); lúc đổi hình khi tay gần ngang vai, bàn tay hẹp lại
rồi mở ra (`HAND_TURN`) để đọc như cổ tay xoay, trừ khi động tác đã đặt `palm`.

### Cổng kiểm mỹ thuật (2026-12-29)

Người vẽ không tự chấm hình của mình. Trước khi đưa người dùng xem, mỗi nhân vật đi qua hai lượt kiểm tách nhau:

1. **Đo** `python tools/animation/art_eval.py check <id>`: dựng từng khung của mọi động tác rồi đo (`animation/character/art_checks.py`): tay to nhỏ,
   giật một khung, khựng, nhịp dưới 60 khung/giây, người lớn không có vai hay tay uốn như ống, tỷ lệ thân người lớn theo mốc cơ thể, mảnh rời, bề dày và màu nét, tỷ lệ đầu theo tuổi, chân trượt, hình bị cắt mép; đồng thời in mười tờ soi vào
   `studio/out/eval/<id>/`.
2. **Soi** bằng agent `.claude/agents/art-critic.md`: một agent mới mỗi vòng, chỉ được đưa tờ soi, không được kể đã sửa gì. Nó chấm chín
   vùng, liệt kê lỗi kèm chỗ nhìn thấy, trả về JSON. `art_eval.py record <id> <phiếu>` nhận phiếu, `art_eval.py gate <id>` mở hoặc đóng cổng.

Chuẩn nằm trong `memory/art_standard.json`; mỗi điều ghi nó xuất phát từ lời nhận xét nào của người dùng. Phiếu gắn với dấu vân tay của
bộ phận và của mã dựng hình, sửa gì thì cổng đóng lại. Cổng mở nghĩa là "đáng để người dùng xem"; chỉ người dùng duyệt. Lời của người dùng
ghi bằng `art_eval.py verdict`, và `art_eval.py calibrate` đo lại các bản đã có lời để xem máy lệch người ở đâu. Mỗi phép đo thuộc một vùng, `calibrate` chỉ so ở những
vùng mà lời người dùng nói tới. Ngày 2026-12-29 cổng mở cho bố và mẹ mà người dùng thấy ngay "tay bị tật", "chưa mượt": từ đó thêm phép đo vai, khuỷu,
bước đi mỗi khung, độ khựng, và agent soi phải đi dọc từng cánh tay qua sáu khớp. Cùng ngày, cổng lại mở cho bản bố mẹ mà người dùng thấy "tỷ lệ cứ sai sai": trước đó máy chỉ đo số đầu,
nên thân hẹp bằng con, tay cụt tới eo, chân ngắn đều lọt. Từ đó đo bốn mốc cơ thể (ngực, chiều cao so với ba bé gốc, khớp hông giữa người, cổ tay
ngang hông). Lần thứ ba, người dùng hỏi "bàn tay bị dị tật à": hai agent soi đã tả đúng (túm đầu nhọn, giống bàn chân thú) nhưng xếp là lỗi nhỏ. Từ đó mỗi bàn tay
được phóng to trong `4_ban_tay` cạnh tay bé gốc, tay trông như bàn chân thú, cục, móng vuốt, xúc xích là lỗi chặn, và máy đo thêm bề ngang bàn tay so với
ống tay áo, độ mập của ngón. Đưa bản bị chê cho một agent soi không biết chuyện thì nó chấm ba lỗi chặn ở bàn tay. Lần thứ tư, bàn tay đã đủ năm ngón mà người dùng vẫn
bảo "tay nó vẫn cứ dị tật thế nào ấy" (tỷ lệ thì "đạt"): lỗi nằm ở cả cánh tay, áo loe vào tay như cánh dơi, khuỷu cong như ống cao su, bàn tay như cái nĩa. Từ đó
chuẩn để so là tay bé gốc đã duyệt, đặt ngay trong tờ soi; máy đo thêm góc nách và góc khuỷu. Đưa chính bản đó cho một agent soi không biết chuyện, với bản hướng dẫn mới, thì nó chấm ba lỗi chặn, cả ba ở tay. Trong lúc sửa, máy đo cho qua mọi hình vẽ
bàn tay buông, còn agent soi lần lượt nhận ra "bàn chân gấu", "hai ngạnh", "thiếu một ngón"; chỉ hết khi đồ lại đúng tay buông đã duyệt của ba bé (`animation/character/hands.py`). Giới hạn: số bản đo lại được còn ít và ngưỡng đặt sau
khi đã biết các bản đó, nên còn phải kiểm chứng bằng các lời duyệt tới; dáng chống hông của trẻ em vẽ liền tay với thân nên tay ở đó chỉ soi bằng mắt.

### Nhân vật mới từ nhân vật gốc

**Người** (`bo` bố, `me` mẹ): hồ sơ có khoá `derive`, không cắt hình mới. `animation/character/derive.py` vẽ người lớn hoàn toàn
bằng bút véc-tơ `animation/character/ink.py`, cùng cỡ nét với ba bé: đầu, váy, chân và giày vẽ một lần; áo, vai, hai tay và bàn tay vẽ lại ở từng
khung theo xương thật (`animation/character/upper.py`, động tác ở `animation/motion/adult_actions.py`). Bản đầu kéo dài tay chân trẻ em ra nên
không có vai, không có khuỷu, vải quần bị sọc; bản hai có khớp nhưng thân vẫn theo cỡ trẻ em nên tỷ lệ sai, bản ba đặt mốc cơ thể trước rồi mới vẽ; bản bốn dựng lại bàn tay từ khối và ngón nhưng cánh tay vẫn như ống; bản năm dựng tay theo đúng tay đã duyệt của ba bé: ống tay áo riêng với góc nách gọn, khuỷu ra góc, ba bàn tay vẽ sẵn (`animation/character/hands.py`). Bạn bè cùng tuổi thì mượn thân, tay, chân của bé gốc rồi đổi màu. `python tools/animation/cast_preview.py` ghép
cả dàn vào một ảnh và một video, đúng tỉ lệ với nhau.

**Con vật** (`cho_dom` chó, `meo_cam` mèo): hồ sơ có khoá `pet`. Con vật thật, bốn chân, không mặc đồ, không đứng như người.
`animation/character/pet.py` vẽ lại thân, chân, đuôi từ bộ xương ở từng khung nên không có chỗ nối để rách; thân nhìn nghiêng, mặt nhìn người
xem. Động tác riêng ở `animation/motion/pet_actions.py`: đứng, đi, ngồi nghiêng đầu, nhảy cẫng.

Các bước và công thức nằm ở `cineweave/skills/new-character/SKILL.md`; agent `.claude/agents/character-maker.md` làm theo đó cho từng nhân vật.
`be_hai_bim` dùng viền mịn như hai cậu bé, dái tai đủ nét, mép bàn tay cắt theo nét; dáng, tay và tỷ lệ y như bản trước. `be_hai_bim_cu` giữ lại viền cũ,
muốn quay về thì chép đè hồ sơ đó lên.

## 4. Cài đặt

```bash
uv venv --python 3.13 .venv
uv pip install bpy yt-dlp numpy pillow scikit-learn sentence-transformers faster-whisper shapely
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
apt-get install -y libegl1 libegl-mesa0 mesa-vulkan-drivers libgles2 ffmpeg   # Blender render Grease Pencil không cần GPU
python -m unittest discover -s tests                             # chạy từ cineweave/learn
```

`memory/index/*.npy` và `*.pt` không commit; `python -m mem3 build && python -m mem3 train` dựng lại.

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
| Video đã xem và ghi chú | **1 / 33**. Sau video đầu, YouTube đòi xác nhận "không phải bot" nên 32 video còn lại chưa tải được |
| Nguồn đã học (`notes/`) | 5 nguồn: 1 video, 2 bộ ghi chú từ sách hướng dẫn Blender (Grease Pencil), 2 bộ từ bài viết trên web (nguyên lý diễn hoạt và chia nhịp; dựng hình và tô màu nhân vật) |
| Memory 3 tầng (`mem3/`, `memory/`) | 466 mục, 1417 cạnh: 306 quan sát, 13 lần luyện tập, 78 kỹ năng, 54 khái niệm, 10 playbook |
| Thư viện vẽ (`studio/`) | `gpkit.py` (vẽ và render Grease Pencil bằng mã), `char.py` (nhân vật vẽ từ bảng tham số dáng), `xmas.py` (đoạn phim) |
| Phim thử | `samples/xmas.mp4`: 6 giây, 144 khung, 24 khung/giây, 1080x1920. Kèm `samples/xmas_storyboard.jpg` (6 khung chính) và `samples/character_sheet.jpg` |

Hai bộ ghi chú từ bài viết trên web được đọc qua công cụ tóm tắt trang, không phải nguyên văn: con số trong đó là
con số bản tóm tắt báo lại. Chỗ nào nguồn không cho số thì ghi chú đánh dấu "heuristic, not from source".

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

Bộ câu hỏi `memory/evalset.json`: 60 câu (30 tiếng Việt, 30 tiếng Anh), đáp án là id mục tầng 2. Người viết bộ này
chỉ đọc thẻ kỹ năng, không chạy tìm kiếm, và tránh dùng lại chữ trong tên thẻ. `python -m mem3 eval`:

| Cấu hình | recall@5 | recall@10 | MRR@10 | nDCG@10 |
|---|---|---|---|---|
| embedder | 0,399 | 0,589 | 0,364 | 0,391 |
| BM25 | 0,374 | 0,429 | 0,436 | 0,385 |
| embedder + BM25 | 0,386 | 0,557 | 0,455 | 0,429 |
| embedder + BM25 + GNN | 0,372 | 0,603 | 0,389 | 0,402 |
| embedder + BM25 + reranker | 0,553 | 0,643 | 0,604 | 0,542 |
| embedder + BM25 + GNN + reranker | **0,578** | **0,688** | **0,618** | **0,570** |

Đọc bảng: reranker là thứ giúp nhiều nhất. GNN kéo thêm được mục đúng vào 10 kết quả đầu (recall@10 tăng) nhưng
nếu không có reranker xếp lại thì nó làm thứ hạng mục đúng đầu tiên kém đi.

Dự đoán cạnh bị giấu khi học GNN (141 cạnh, `memory/index/gnn_report.json`): vector chữ thuần MRR 0,229, hits@10
0,447; GNN MRR 0,355, hits@10 0,582; GNN khi không cho xem hàng xóm (cách mã hoá câu hỏi) MRR 0,285, hits@10 0,560.
Con số này dao động giữa các lần học: lần học ngay trước đó trên gần như cùng đồ thị cho GNN MRR 0,261, hits@10
0,532.

Bảng truy hồi ở trên đo khi memory có 12 lần luyện tập; sau đó thêm 1 lần nữa và học lại GNN, chưa đo lại.

Memory còn nhỏ (5 nguồn) và bộ câu hỏi chỉ 60 câu, nên chênh lệch vài phần trăm giữa các cấu hình chưa nói được gì
chắc chắn.

## 3. Vẽ: `studio/`

```bash
cd cineweave/learn/studio
python sheet.py                      # bảng nhân vật: 4 dáng, 2 kiểu ánh sáng -> out/sheet.png
python xmas.py --still 80            # một khung đủ nét -> out/xmas_0080.png (khoảng 12 giây)
python xmas.py --draft               # bản nháp nửa độ phân giải để soát chuyển động (khoảng 1 giây/khung)
python xmas.py                       # bản đủ nét -> out/xmas.mp4 (khoảng 12 giây/khung trên CPU)
python xmas.py --range 46 80         # chỉ render lại một đoạn
```

Không có hình vẽ tay hay ảnh AI nào: mọi nét là toạ độ do mã tính ra rồi đưa vào Grease Pencil.

- **Nhân vật** (`char.py`): một bảng tham số dáng (ép-giãn, nhún, nghiêng, góc hai tay, mắt, miệng...) sinh ra toàn
  bộ hình. Mỗi bộ phận là một đường kín dùng chung cho mảng tô, mảng bóng và nét viền. Nét viền màu tím sẫm, đậm
  nhạt theo hướng sáng. Hình được vẽ lại ở mỗi khung nên nét rung nhẹ như vẽ tay.
- **Ánh sáng**: giữ màu gốc của nhân vật, nhân với màu sáng và màu bóng của hai trạng thái (đêm trăng, đèn ấm) rồi
  pha theo thời gian. Khi đèn cây lên, ánh trăng thành viền sáng mảnh ở mép mũ, tóc, áo.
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

Chỗ còn yếu, đã biết: nhân vật chỉ có một góc nhìn (chưa có bảng xoay), chưa nghiêng vai và hông ngược nhau, chưa
có bóng đổ của tay lên thân, nền chưa có phối cảnh. Chuyển động mới được soát trên bảng khung hình, chưa có người
xem bản chạy thật.

## 4. Cài đặt

```bash
uv venv --python 3.13 .venv
uv pip install bpy yt-dlp numpy pillow scikit-learn sentence-transformers faster-whisper
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
apt-get install -y libegl1 libegl-mesa0 mesa-vulkan-drivers libgles2 ffmpeg   # Blender render Grease Pencil không cần GPU
python -m unittest discover -s tests                             # chạy từ cineweave/learn
```

`memory/index/*.npy` và `*.pt` không commit; `python -m mem3 build && python -m mem3 train` dựng lại.

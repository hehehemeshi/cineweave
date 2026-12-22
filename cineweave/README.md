# CineWeave

CineWeave là một pipeline nhiều tác nhân nhận vào một ý tưởng truyện và cho ra:
- một truyện ngắn đã qua kiểm tra;
- storyboard;
- kịch bản video có lời dẫn;
- gói prompt để dựng video bằng AI;
- một báo cáo thực nghiệm dạng HTML.

Mọi thông tin của câu chuyện được giữ trong một **memory**: thế giới, nhân vật, hành trình, kịch bản, shot. Memory chỉ thay đổi qua các đề xuất (proposal) đã được Creative Director duyệt. Văn bản viết ra phải đi theo memory.

- Code chỉ dùng thư viện chuẩn của Python (đã chạy thử trên Python 3.12).
- Writer là Qwen3-14B cộng LoRA phong cách William Morris, chạy trên Colab.
- Các vai còn lại (Story Architect, Creative Director, picker, biên tập viên, người đọc, Visual Designer) là agent Claude, do Claude Code điều phối.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `memory.py` | Cửa vào dòng lệnh |
| `authormem/` | Mã nguồn chính. `pipeline.py` (35 bước), `canon.py` (proposal, review, commit), `loader.py` / `state.py` / `checks.py` (memory và bộ kiểm), `card.py` (thẻ cảnh cho writer), `visual.py` / `cine.py` / `videoscript.py` / `production.py` (storyboard, lớp điện ảnh, kịch bản video, gói dựng), `report_html.py` (báo cáo) |
| `schema/` | `memory.schema.json`: schema của memory, proposal và review |
| `docs/` | `QUY-TRINH.md` (các bước: ai làm, làm gì, đầu ra), `worldbuilding-memory-catalog.md` / `.json` (291 thành phần memory dựng thế giới đã brainstorm, mỗi cái ghi đã có trong memory chưa, ở đâu, ví dụ thật), `memory-design-thao-luan.md` + `nguon-thiet-ke/` (nguyên văn các buổi thiết kế memory và tài liệu nghiên cứu làm nguồn), `role-contracts.md` (hợp đồng từng vai), `role-briefs/` (brief giao cho từng agent), `memory-layer.md` (mô tả tầng memory) |
| `skills/` | Skill Claude Code: `cineweave` (vòng điều phối), `cinematic-checklist` (11 khía cạnh điện ảnh) |
| `colab/` | `qwen_writer.ipynb` (viết nháp), `train_unit_g4.ipynb` (huấn luyện LoRA v5-unit), `train_dunsany_colab.ipynb` và `train_dunsany_round2.ipynb` (writer Dunsany, vòng 1 và 2, có sẵn dữ liệu), `qwen_instruct_jobs.ipynb`, cùng script sinh notebook |
| `scripts/` | Công cụ phụ: dữ liệu SFT, cứu nhịp thiếu (beat_rescue), đo phong cách |
| `worlds/` | Các memory. `elder-thirty` là truyện mẫu đã chạy xong ("The Thirtieth Morning", bản 6). `tale-e2e` là truyện gốc "The Elder Cup". Còn lại là các thế giới mẫu cho test |
| `runs/pipe-elder-thirty/` | Mọi dữ liệu trung gian của lần chạy mẫu: brief, proposal, review, bản nháp Qwen, lượt chọn, ghép, người đọc, eval, sổ chi token |
| `tests/` | 228 test (`python3 -m unittest discover -s tests`) |
| `data/rehearsal-morris/` | Dữ liệu mẫu cho test |

Kết quả của mọi lần chạy được ghi vào `upload-g4/` (tạo tự động): `tale-doc/` cho truyện, `report/` cho báo cáo HTML, `output/<tên truyện>/` cho gói kết quả.

## Memory và bước dựng thế giới (world building)

Mỗi truyện là một thư mục trong `worlds/<tên>/`. Ví dụ đầy đủ là `worlds/elder-thirty/`:

| Phần | File | Ai tạo |
|---|---|---|
| Thế giới | `world/`: meta, places, factions, items, power (luật phép), secrets, rules (luật cứng h1–h4), society, themes, prehistory | Stage `world`: Story Architect, brief `docs/role-briefs/sa_world_from_wish.md` |
| Nhân vật | `characters/c_*.json`: muốn gì, vết thương, giọng, ngoại hình, cung phát triển, trạng thái ban đầu | Stage `world` |
| Hành trình | `journey/`: journey (chủ đề, đầu, cuối), chapters, threads, `stage-NN.json` (các cảnh và sự kiện) | Stage `world`, rồi `outline_review` (CD duyệt, tối đa 2 vòng) |
| Kịch bản | `script` của từng cảnh trong `stage-NN.json`, chia theo nhịp (beat) | Stage `script` → `script_review` → `script_commit`, rồi `script_read` (người đọc lạnh soát logic) → `script_fix` |
| Hình | `visual/`: style, shots-NN, keyframes-NN, cine-NN | Stage `vd` → `vd_review` → `vd_commit`, rồi `cine_vd` → `cine_review` → `cine_commit` |

Danh mục đầy đủ mọi thành phần đã brainstorm cho memory dựng thế giới nằm ở `docs/worldbuilding-memory-catalog.md`. Tổng 291 thành phần: 154 đã có trong schema và có dữ liệu; 40 có trong schema nhưng chưa có dữ liệu; 40 có trong code nhưng chưa có trong schema; 50 mới bàn, chưa làm; 7 đã bỏ. Phần cuối của danh mục ghi việc cần làm cho từng thành phần chưa làm.

**Luật cứng được kiểm bằng code** (từ 2026-12-17). Mỗi luật trong `world/rules.json` có thể kèm `check`: một danh sách phép kiểm, mỗi phép thuộc một trong 6 loại (`skill_users`, `skill_limit`, `use_brings`, `no_revival`, `no_skill_with`, `forbid_change`). `memory.py check` chạy các phép kiểm này trên toàn bộ hành trình, và mỗi lần phạm luật là một lỗi `HARD_RULE`. Ví dụ, nếu dùng Cup hai lần trong 30 ngày, lệnh kiểm báo: "phạm luật h3 … dùng lại sau 4 ngày". Luật chưa có `check` sinh cảnh báo `HARD_RULE_UNCHECKED`. Luật ghi `"check": []` kèm `note` nghĩa là đã khai rằng code không kiểm được luật đó. Định nghĩa từng loại nằm ở `authormem/hard_rules.py`.

**Kiểm hạn chót của lời thề** (`DEADLINE`, từ 2026-12-17). Một lời thề gắn với thời hạn có thể ghi `deadline` {from: cảnh, days, time} và `unless` {skill, who}, tức việc nào giải được lời thề. Code tính ngày và giờ thật của mọi cảnh, rồi cảnh báo khi lời thề được giải sau hạn, hoặc khi hạn đã qua mà không cảnh nào nhắc tới lời thề. Cảnh báo này thuộc nhóm logic, nên bước `plan` dừng lại để Story Architect sửa trước khi viết. Ví dụ trên elder-thirty, lệnh kiểm báo: "lời thề của c_ragnald hạn ngày 602 lúc dawn, nhưng đến cảnh s3-2 (ngày 602 lúc afternoon) mới được giải". Đây cũng là lỗi mà hai người đọc đã chỉ ra.

**Kiểm người thương đứng nhìn** (`PROTECTOR_IDLE`, nhóm logic). Khi một người bị kẻ khác làm hại (thương tích hoặc cái chết có ghi `by`), ai có mặt mà thương người đó, như cha mẹ, con, người yêu hay người đã hứa hôn, phải hành động. Nếu không, cảnh phải ghi lý do trong `holds_back` {who: why}. Trên elder-thirty, phép kiểm này bắt được lỗi Ragnald đứng sau màn nhìn con uống thuốc độc. Code chỉ đòi phải có lý do; lý do đó có thuyết phục hay không vẫn do người đọc và CD phán.

Memory có số phiên bản; mỗi lần ghi tăng thêm 1. `python3 memory.py schema worlds/<tên>` kiểm toàn bộ memory. `python3 memory.py view worlds/<tên> story 1` in memory của chương 1. Toàn bộ lịch sử tạo memory của truyện mẫu nằm trong `runs/pipe-elder-thirty/`: `sa_*.proposal.json` cho đề xuất, `reviews/` cho các lần duyệt, `script_read/` cho người đọc kịch bản.

## Cài đặt

```bash
python3 --version                           # đã thử với 3.12; không cần pip install
python3 -m unittest discover -s tests       # kiểm tra: 228 test, OK
```

### Chạy trên máy mới: cần gì

| Phần | Máy mới cần | Có trong bộ này? |
|---|---|---|
| Code, memory, kiểm tra, các bước tự động | Python 3 (đã thử 3.12) | Có. Giải nén, `cd cineweave`, chạy test là xong |
| Dựng thế giới, kịch bản, duyệt, chọn, ghép, người đọc, storyboard, eval | Claude Code. Chép `skills/` vào `.claude/skills/` của thư mục chứa `cineweave/` (hoặc của chính `cineweave/`), mở Claude Code ở `cineweave/` và nói "chạy cineweave cho ý tưởng …" | Có: brief cho từng vai trong `docs/role-briefs/`, skill trong `skills/` |
| Writer Qwen (bước write1/write2) | Google Colab có GPU từ 15 GB, cùng **adapter LoRA v5-unit** trên Drive tại `My Drive/author-memory/runs/morris-qwen3-14b-v5-unit/lora_unit/` | **Không có adapter** (nằm trên Drive của nhóm). Có notebook `colab/qwen_writer.ipynb`; muốn tự huấn luyện lại thì dùng `colab/train_unit_g4.ipynb` và dữ liệu từ `scripts/sft_units.py` |
| Không có GPU hoặc adapter | Thêm `--writer claude` khi chạy `new`: Claude Sonnet viết thay Qwen, không cần Colab | Có |

Đã thử: giải nén bộ zip vào một thư mục mới. 228 test chạy đạt. Một truyện mới chạy được từ `new` tới bước dựng thế giới, và brief in ra không chứa đường dẫn của máy cũ.

Các bước do agent làm cần Claude Code. Chép thư mục `skills/` vào `.claude/skills/` của dự án để dùng skill `cineweave`.

## Sử dụng

### 1. Xem lần chạy mẫu

```bash
python3 memory.py pipeline worlds/elder-thirty              # trạng thái từng bước
python3 memory.py pipeline worlds/elder-thirty reporthtml   # dựng lại báo cáo -> upload-g4/report/elder-thirty/index.html
python3 memory.py pipeline worlds/elder-thirty cinecheck    # độ phủ cinematic checklist của kịch bản video
python3 memory.py view worlds/elder-thirty visual s2-2      # memory của một cảnh: kịch bản, trạng thái nhân vật
```

### 2. Chạy một truyện mới

1. Viết ý tưởng vào một file `.md`: tiền đề, nhân vật, giọng, kết, và danh sách bắt buộc phải có. Xem mẫu ở `runs/pipe-elder-thirty/wish.md`.
2. Tạo run:
   ```bash
   python3 memory.py pipeline worlds/<ten> new --wish <file.md> --scope video --budget 2500000 \
       --compare-with upload-g4/tale-doc/<truyen-cu>.md     # tuỳ chọn: thêm bước so sánh mù A/B
   ```
   `--scope` có ba mức: `prose` (chỉ văn), `storyboard` (văn và shot), `video` (đủ, có lời dẫn và gói dựng).
3. Lặp lệnh sau:
   ```bash
   python3 memory.py pipeline worlds/<ten> run
   ```
   Lệnh này chạy mọi bước tự động và dừng ở bước kế tiếp cần một trong hai thứ:
   - **agent:** lệnh in ra file brief. Giao từng brief cho một agent Claude (skill `cineweave` làm việc này), rồi ghi token đã tiêu: `python3 memory.py pipeline worlds/<ten> spend <vai> <số token>`.
   - **GPU:** lệnh in đường dẫn tới `upload-g4/pipeline/<ten>/HUONG-DAN-write1.md`. Bạn tải `write1_in.jsonl` lên Drive vào `runs/morris-qwen3-14b-v4/jobs/<ten>/`, chạy `qwen_writer.ipynb` trên Colab (Run all), rồi tải `write1_out.jsonl` về `runs/pipe-<ten>/`.
4. Trước bước `reporthtml`, viết `runs/pipe-<ten>/report_notes.json`. File này chứa tóm tắt, giả thuyết, phát hiện, khuyến nghị và giới hạn; cấu trúc của nó ghi trong `skills/cineweave/SKILL.md`. Không có file này thì báo cáo vẫn được dựng, chỉ thiếu phần nhận định.
5. Khi lệnh báo `all stages done`, kết quả nằm trong `upload-g4/output/<tên truyện>/`:

| Thư mục | Có gì |
|---|---|
| `00-thanh-pham` | truyện, video script, cinecheck |
| `01`–`05` | sản phẩm của từng vai |
| `06-danh-gia` | người đọc, báo cáo pipeline |
| `07-san-xuat` | dựng video: `elements.md`, rồi `kling.md` hoặc `seedance.md`, rồi `dung-phim.csv` |
| `08-bao-cao-thuc-nghiem` | báo cáo HTML |

### 3. Các lệnh hay dùng khác

| Lệnh | Việc |
|---|---|
| `python3 memory.py apply WORLD PROPOSAL [--review R --commit]` | Thử một proposal trên bản sao; ghi vào memory chỉ khi có review `approve` |
| `python3 memory.py pipeline WORLD cinelint N PROPOSAL` | Kiểm lớp điện ảnh của chương N |
| `python3 memory.py pipeline WORLD voapply` | Dựng lời dẫn từ số mệnh đề agent chọn, rồi kiểm |
| `python3 memory.py schema WORLD` | Kiểm mọi file của memory theo schema |

## Chi phí và thời gian (đo trên lần chạy mẫu)

| Phạm vi | Token Claude | GPU |
|---|---|---|
| `video`, 3 chương, 82 shot | 2,49 triệu | 1 lượt Colab, 400 bản nháp |
| `prose` | khoảng 1,3 triệu (ước tính) | như trên |

Chi tiết theo từng bước có trong `docs/QUY-TRINH.md`.

## Quy tắc

- Memory là canon. Agent chỉ ghi memory qua proposal cộng review; mỗi tài liệu được tối đa 2 vòng sửa.
- Văn thô của Qwen được giữ nguyên. Biên tập viên chỉ sửa dữ kiện và ghi lại từng chỗ sửa.
- Không huấn luyện Qwen bằng lựa chọn hay sửa của Claude.
- Không dùng gói pip/npm ngoài thư viện chuẩn. Token Hugging Face chỉ để trong Colab Secrets.

# Đề xuất tổ chức lại repo cineweave theo tầng

Trạng thái: **đề xuất, chưa di chuyển tệp nào**. Viết ngày 2026-12-27 trên nhánh `claude/peaceful-bell-h1lskz`.

## 1. Hiện trạng

| Khu vực | Nội dung | Vấn đề bảo trì |
|---|---|---|
| `cineweave/authormem/` (28 tệp, ~7.500 dòng) | Pipeline truyện: bộ nhớ tác giả, kiểm tra, kịch bản, sản xuất, báo cáo | Một thư mục phẳng chứa mọi tầng; `pipeline.py` 1.282 dòng, `checks.py` 729, `report_html.py` 686 |
| `cineweave/scripts/` (23 tệp) | Lệnh chạy tay: chọn truyện, chấm, sửa, dựng dữ liệu huấn luyện | Lẫn lệnh dùng thường xuyên với lệnh thử một lần; 32 chỗ sửa `sys.path` thay vì cài gói |
| `cineweave/colab/`, `upload-g4/` | Notebook huấn luyện và sinh notebook | Notebook sinh ra nằm cạnh mã sinh; `upload-g4` là dữ liệu đầu ra nhưng nằm trong mã |
| `cineweave/observability/` | Langfuse, MCP, phát lại lần chạy | Ổn, chỉ cần đổi chỗ |
| `cineweave/learn/` (145 tệp) | Hoạt hình Sao: `studio/` (20 tệp phẳng), `mem3/`, `memory/`, `notes/`, `tools/` | `studio/` lẫn thư viện (`cast.py` 945 dòng, `char.py`, `gpkit.py`) với từng phim (`xmas.py`, `gift.py`, `dance.py`) và bản thử |
| `cineweave/worlds/` (1.341 tệp), `runs/`, `data/` | Dữ liệu thế giới truyện, lần chạy, bộ tập dượt | Dữ liệu nằm trong gói mã |
| Gốc repo: `demo/`, `outputs/`, `slides_work/`, `peaceful-bell-h1lskz/` | Video demo, báo cáo, slide, một tệp Colab lạc | Sản phẩm trình bày lẫn với mã; `peaceful-bell-h1lskz/` là thư mục lạc do Colab lưu nhầm |
| `cineweave/memory.py` (9 dòng), `schema/`, `skills/`, `tests/` | Lối vào cũ, schema, skill, test | Test chỉ phủ pipeline truyện; test của `learn` nằm riêng |

Hai nhánh khác đang lệch xa nhánh này và sẽ xung đột nếu đổi tên thư mục:

- `claude/bold-mayer-q1uj9h`: thêm 677 tệp trong `cineweave/blender/` (chưa có trên nhánh này).
- `claude/dunsany-dataset`: đổi 1.220 tệp trong `worlds/`, `runs/`, `data/`, `upload-g4/`.

## 2. Nguyên tắc

1. **Tầng trên chỉ gọi tầng dưới.** Không có import ngược; một test kiểm tra luật này.
2. **Mã, dữ liệu, sản phẩm tách nhau.** Mã trong `src/`, dữ liệu trong `data/`, thứ sinh ra trong `out/` (không commit) hoặc `deliverables/` (commit có chủ đích).
3. **Một gói cài được.** `pyproject.toml` ở gốc, `pip install -e .`, bỏ hết `sys.path`.
4. **Hành vi không đổi.** Mỗi bước di chuyển: toàn bộ test qua, phim đã duyệt render ra khung giống cũ.
5. **Giữ lịch sử.** Dùng `git mv`, mỗi bước một commit nhỏ.

## 3. Cấu trúc đích

```
cineweave/                      (gốc repo)
  pyproject.toml
  README.md
  src/cineweave/
    core/           # tầng 0: không phụ thuộc gì trong repo
      schema.py  base.py  tracing.py  hard_rules.py
    memory/         # tầng 1: bộ nhớ tác giả và thế giới truyện
      loader.py  genre.py  state.py  canon.py  card.py  corpus.py  packs/
    checks/         # tầng 2: luật và phép đo
      checks.py  cinecheck.py  sbcheck.py  measure.py
    writing/        # tầng 3: viết và sửa
      draft.py  assemble.py  train_card.py  scriptread.py  roledocs.py
    production/     # tầng 4: từ truyện sang hình và tiếng
      cine.py  visual.py  videoscript.py  vo_qwen.py  production.py
    pipeline/       # tầng 5: điều phối
      pipeline.py (tách thành stages/)  cli.py
    reporting/      # tầng 5: báo cáo
      report.py  report_html.py
    observability/  # tầng 5: Langfuse, MCP, phát lại
    animation/      # hoạt hình 2D (từ learn/studio), cũng chia tầng
      core/         gpkit, màu, ánh sáng, bút vẽ          (từ gpkit.py, một phần char.py)
      character/    rig.py, draw.py, checks.py, sheet.py   (tách cast.py), outfits, acting
      motion/       motion.py, gait
      stage/        sets.py, props.py, assets.py
      audio/        music.py
      film/         board, render, encode, post            (tách film.py)
    learning/       # bộ nhớ 3 tầng và thu thập tri thức
      mem3/  crawl.py  briefs/
  films/            # mỗi phim một tệp, chỉ gọi cineweave.animation
    xmas.py  gift.py  dance.py  _template.py
  tools/            # lệnh chạy tay còn dùng (từ scripts/)
    dataset/  review/  training/
  notebooks/        # mã sinh notebook + notebook (từ colab/)
  data/
    worlds/  runs/  rehearsal/  upload-g4/
    animation/      memory (tier2, tier3, cast, ideas), notes, sources.json
  tests/
    story/  animation/  learning/  test_layers.py
  docs/
    architecture.md  QUY-TRINH.md  role-briefs/ ...
  skills/
  deliverables/     # sản phẩm đã giao: demo/, outputs/, slides, phim mẫu
```

Thứ tự phụ thuộc cho pipeline truyện, suy từ import hiện có:

`core → memory → checks → writing / production → pipeline, reporting, observability`

Một điểm cần gỡ trước: `card.py` và `canon.py` (bộ nhớ) đang import `checks.py`, tức tầng dưới gọi tầng trên. Phần luật mà chúng dùng sẽ chuyển xuống `core/` hoặc `memory/`.

## 4. Bảng chuyển chỗ (rút gọn)

| Hiện tại | Chỗ mới |
|---|---|
| `cineweave/authormem/{schema,base,tracing,hard_rules}.py` | `src/cineweave/core/` |
| `cineweave/authormem/{loader,genre,state,canon,card,corpus}.py`, `packs/` | `src/cineweave/memory/` |
| `cineweave/authormem/{checks,cinecheck,sbcheck,measure}.py` | `src/cineweave/checks/` |
| `cineweave/authormem/{draft,assemble,train_card,scriptread,roledocs}.py` | `src/cineweave/writing/` |
| `cineweave/authormem/{cine,visual,videoscript,vo_qwen,production}.py` | `src/cineweave/production/` |
| `cineweave/authormem/{pipeline,cli}.py` | `src/cineweave/pipeline/` |
| `cineweave/authormem/{report,report_html}.py` | `src/cineweave/reporting/` |
| `cineweave/observability/` | `src/cineweave/observability/` |
| `cineweave/learn/studio/{gpkit,char,cast,acting,checks,motion,sets,props,assets,music,film}.py` | `src/cineweave/animation/<tầng>/` |
| `cineweave/learn/studio/{xmas,short,gift,dance}.py`, `film_template.py` | `films/` |
| `cineweave/learn/studio/{gpkit_demo,gait_test,dance_idea,sao_compare,sheet}.py` | `tools/animation/` |
| `cineweave/learn/{mem3,tools,briefs}` | `src/cineweave/learning/` |
| `cineweave/learn/{memory,notes,sources.json}` | `data/animation/` |
| `cineweave/learn/samples/` | `deliverables/animation/` |
| `cineweave/scripts/` | `tools/` (chia nhóm; lệnh không còn dùng thì hỏi bạn trước khi xoá) |
| `cineweave/colab/` | `notebooks/` |
| `cineweave/{worlds,runs,data,upload-g4}` | `data/` |
| `cineweave/tests/`, `cineweave/learn/tests/` | `tests/story/`, `tests/animation/` |
| `cineweave/docs/`, `cineweave/skills/`, `cineweave/schema/` | `docs/`, `skills/`, `src/cineweave/core/schema/` |
| `demo/`, `outputs/`, `slides_work/` | `deliverables/` |
| `peaceful-bell-h1lskz/` (tệp Colab lạc), `cineweave/memory.py` (9 dòng) | xoá sau khi bạn đồng ý |

Tên cũ `authormem` giữ lại một bản chuyển tiếp (`authormem/__init__.py` import lại từ chỗ mới) trong một thời gian, để notebook và lệnh cũ không gãy.

## 5. Thứ tự làm

| Bước | Việc | Rủi ro |
|---|---|---|
| 0 | Gộp hai nhánh kia vào `main` trước (hoặc bạn xác nhận chúng dừng), nếu không đổi tên thư mục sẽ xung đột hàng nghìn tệp | Cần bạn quyết |
| 1 | `pyproject.toml`, cài gói, bỏ `sys.path`; chưa đổi chỗ gì | Thấp |
| 2 | `learn/studio` → `animation/` theo tầng, tách `cast.py` và `film.py`; phim sang `films/` | Thấp: chỉ phiên này dùng |
| 3 | `authormem` → các tầng, gỡ import ngược, giữ bản chuyển tiếp | Vừa |
| 4 | Tách `pipeline.py`, `checks.py`, `report_html.py` thành tệp nhỏ theo trách nhiệm | Vừa |
| 5 | Dữ liệu sang `data/`, sản phẩm sang `deliverables/`; sửa đường dẫn trong mã, notebook, skill | Cao nhất: đụng nhánh `dunsany-dataset` |
| 6 | `tests/test_layers.py` cấm import ngược; viết `docs/architecture.md`; cập nhật README và skill | Thấp |

Kiểm sau mỗi bước: 21 tệp test của pipeline truyện, 32 test của `learn`, `film.py check` cho ba phim, một khung của "Jingle Loop" so với khung đã lưu.

## 6. Điều cần bạn quyết

1. Hai nhánh `bold-mayer` và `dunsany-dataset`: gộp trước, hay tôi chỉ làm phần không đụng tới chúng (bước 1–4 và 6)?
2. Có giữ tên gói `authormem` làm bản chuyển tiếp không?
3. `cineweave/blender/` (trên nhánh `bold-mayer`) sẽ vào `src/cineweave/animation3d/` hay giữ nguyên?

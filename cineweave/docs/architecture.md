# Kiến trúc cineweave

Cập nhật 2026-12-27. Luật: **tầng trên chỉ gọi tầng dưới**, kiểm bằng `tests/test_layers.py`.

## Sơ đồ thư mục

```
pyproject.toml            gói cài được: pip install -e .   (hoặc uv pip install -e .)
src/cineweave/
  core/        0  base, schema, tracing, hard_rules, paths
  memory/      1  genre, packs/, loader, state, corpus, visual
  checks/      2  checks, sbcheck, cinecheck, measure
  writing/     3  card, canon, draft, train_card, assemble, scriptread, roledocs, readback, chunk_pick
  production/  4  cine, videoscript, vo_qwen, production
  pipeline/    5  pipeline, cli
  reporting/   5  report, report_html
  tools/       6  lệnh chạy tay: judge, pick8, fix8, revise, discriminate, make_schema, sft_units ...
  observability/ 6  Langfuse, phát lại lần chạy, máy chủ MCP
  animation/      hoạt hình 2D vẽ bằng code, có tầng riêng
    core/      0  gpkit (vẽ, dựng hình), char (bút, màu, ánh sáng)
    audio/     0  music
    character/ 1  cast (bộ xương, trang phục, soát dáng), acting, checks
    motion/    1  motion
    stage/     2  sets, props
    film/      3  film (quy trình một phim), assets, film_template
    paths.py      nơi duy nhất biết dữ liệu hoạt hình nằm ở đâu
  learning/       mem3 (bộ nhớ ba tầng), crawl, watch
films/                    mỗi phim một tệp: xmas, short, gift, dance (+ dance_idea, kịch bản .md)
tools/animation/          công cụ thử một lần: gpkit_demo, gait_test, sao_compare, sheet
tests/test_layers.py      luật kiến trúc
cineweave/                dữ liệu và phần chưa chuyển (xem "Chưa chuyển")
  authormem/              tên cũ, chỉ còn bản chuyển tiếp sang src/cineweave
  learn/                  dữ liệu hoạt hình: notes/, memory/, briefs/, samples/, studio/out/ + bản chuyển tiếp tên cũ
  worlds/ runs/ data/ upload-g4/   dữ liệu truyện
  scripts/ colab/ observability/ tests/ docs/ skills/ schema/
```

## Luật

1. Mô-đun chỉ import tầng có số nhỏ hơn hoặc bằng. `pipeline` và `reporting` cùng tầng 5 vì gọi lẫn nhau.
2. Phần truyện không import `animation` hay `learning`.
3. Import bằng tên đầy đủ (`from cineweave.memory.loader import ...`), không dùng import tương đối, không sửa `sys.path`.
4. Không mô-đun nào tự suy đường dẫn dữ liệu từ `__file__`. Dùng `cineweave.core.paths.DATA_ROOT` (đổi được bằng biến
   môi trường `CINEWEAVE_HOME`) và `cineweave.animation.paths`.
5. Thêm mô-đun mới: chọn tầng theo thứ nó cần gọi, không theo chủ đề. Nếu nó cần gọi lên trên thì nó ở sai tầng.

## Khác với bản đề xuất

- `visual` nằm ở `memory` (tầng 1) vì `checks` cần nó.
- `card` và `canon` nằm ở `writing` (tầng 3) vì chúng gọi `checks.validate`.
- `assets` (danh mục asset) nằm ở `animation/film` vì nó gọi quy trình phim.
- `readback` và `chunk_pick` (trước ở `scripts/`) nằm ở `writing` vì `pipeline` và `cine` gọi chúng; nhờ vậy gói không còn chỗ nào sửa `sys.path`.

## Tên cũ còn chạy

| Tên cũ | Mã thật |
|---|---|
| `authormem.<x>` (từ `cineweave/`) | `cineweave.<tầng>.<x>` |
| `python memory.py ...` | `cineweave.pipeline.cli` (lệnh `cineweave` sau khi cài) |
| `import cast`, `gpkit`, `char`... (từ `learn/studio`) | `cineweave.animation.<tầng>.<x>` |
| `python film.py <phim> <việc>` (từ `learn/studio`) | `python -m cineweave.animation.film.film <phim> <việc>` |
| `python -m mem3 ...` (từ `cineweave/learn`) | `python -m cineweave.learning.mem3 ...` |
| `learn/tools/crawl.py`, `watch.py` | `cineweave.learning.crawl`, `cineweave.learning.watch` |
| `python3 scripts/<x>.py ...` (từ `cineweave/`) | `python -m cineweave.tools.<x>` (`readback`, `chunk_pick`: `cineweave.writing`) |
| `observability/<x>.py` (cả đường dẫn trong `.mcp.json`) | `cineweave.observability.<x>` |

Bản chuyển tiếp là mô-đun vài dòng trỏ sang mã thật. Xoá khi notebook, skill và tài liệu đã dùng tên mới.

## Chưa chuyển

| Việc | Lý do |
|---|---|
| `worlds/`, `runs/`, `data/`, `upload-g4/` sang `data/` | Nhánh `claude/dunsany-dataset` đang đổi 1.220 tệp ở đó |
| `cineweave/blender/` | Chỉ có trên nhánh `claude/bold-mayer-q1uj9h` |
| `colab/make_*.py` (trình sinh notebook) | Notebook đã tải về dùng đường dẫn cũ; sẽ sang `notebooks/` cùng lúc với dữ liệu |
| Tách `pipeline.py` (1.282 dòng), `checks.py`, `report_html.py`, `cast.py` (hơn 1.000 dòng), `char.py` | Việc riêng, làm từng tệp có test bảo vệ |
| `cineweave/tests`, `cineweave/learn/tests` sang `tests/` | Test dựa vào vị trí dữ liệu cạnh nó |
| `demo/`, `outputs/`, `slides_work/` sang `deliverables/`; xoá `peaceful-bell-h1lskz/` | Chờ bạn đồng ý |

## Chạy test

```
python -m unittest discover -s tests                      # luật kiến trúc (4)
cd cineweave && python -m unittest discover -s tests      # phần truyện (247)
cd cineweave/learn && python -m unittest discover -s tests  # hoạt hình và bộ nhớ (32)
```

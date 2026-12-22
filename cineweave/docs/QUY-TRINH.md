# Quy trình CineWeave: từ ý tưởng đến truyện, storyboard, kịch bản video và báo cáo

Mỗi bước là một *stage* của `authormem/pipeline.py`. Lệnh `python3 memory.py pipeline worlds/<w> run` chạy mọi bước tự động (code) và dừng ở bước cần agent hoặc GPU, in ra brief phải đưa cho agent. Người điều phối (Claude Code, skill `skills/cineweave`) giao brief cho agent, ghi token bằng `pipeline worlds/<w> spend <vai> <token>`, rồi chạy `run` tiếp.

| # | Bước (stage) | Ai làm | Làm gì | Đầu ra |
|---|---|---|---|---|
| 1 | `world` | Claude (default model) | Story Architect dựng thế giới, nhân vật, hành trình 3 chương từ ý tưởng | `worlds/<w>/world, characters, journey` |
| 2 | `outline_review` | Claude (default model) | Creative Director duyệt dàn ý (approve / revise, tối đa 2 vòng) | `reviews/outline.json` |
| 3 | `script` | Claude (default model) | Story Architect viết kịch bản từng nhịp (beat) cho mọi cảnh | `sa_script.proposal.json` |
| 4 | `script_review` | Claude (default model) | Creative Director duyệt kịch bản | `reviews/script.json` |
| 5 | `script_commit` | Code (Python) | Ghi kịch bản vào memory nếu review khớp task_id | `memory vN` |
| 6 | `plan` | Code (Python) | Kiểm schema + logic của memory | `plan.json` |
| 7 | `script_read` | Claude, người đọc lạnh | Người đọc kịch bản lạnh: tìm lỗi logic trước khi viết văn | `script_read/read.json` |
| 8 | `script_fix` | Claude (default model) | SA sửa các lỗi người đọc kịch bản nêu | `script_read/fix_rN.proposal.json` |
| 9 | `script_fix_review` | Claude (default model) | CD duyệt bản sửa | `script_read/review_rN.json` |
| 10 | `script_fix_commit` | Code (Python) | Ghi bản sửa vào memory | `script_read/fix_rN.committed` |
| 11 | `pack` | Code (Python) | Cắt kịch bản thành unit 3 nhịp, viết thẻ (card) cho writer | `units.json, write1_in.jsonl` |
| 12 | `write1` | Qwen3-14B + LoRA v5 (Colab GPU) | Qwen viết 8 bản nháp cho mỗi unit | `write1_out.jsonl` |
| 13 | `pick1` | Claude Sonnet | Một agent chọn bản nháp tốt nhất mỗi unit, cắt đuôi, đánh dấu cần viết lại | `pick/pick1_ch*.json` |
| 14 | `pack2` | Code (Python) | Gói các unit cần viết lại (kèm đoạn đầu đã chọn) | `write2_in.jsonl` |
| 15 | `write2` | Qwen3-14B + LoRA v5 (Colab GPU) | Qwen viết lại 16 bản cho unit còn thiếu nhịp | `write2_out.jsonl` |
| 16 | `pick2` | Claude Sonnet | Chọn vòng 2 | `pick/pick2_ch*.json` |
| 17 | `collect` | Code (Python) | Ghép các bản đã chọn thành văn từng cảnh | `prose-raw/*.txt, collect.json` |
| 18 | `check` | Code (Python) | Kiểm văn bằng code: tên lạ, ngôi kể, từ hiện đại, lặp, rò chỉ dẫn thẻ | `prose_check.json` |
| 19 | `stitch` | Claude Sonnet | Biên tập nối mối ghép, chỉ sửa lỗi sự kiện (giữ bản thô) | `stitch.json, prose/*.txt` |
| 20 | `assemble` | Code (Python) | Ráp truyện hoàn chỉnh | `tale.md` |
| 21 | `readers` | Claude, người đọc lạnh | Hai người đọc lạnh chấm điểm văn (mục tiêu 6.5/10) | `readers/prose1.md, prose2.md` |
| 22 | `vd` | Claude Sonnet | Visual Designer: shot và keyframe từng chương (stage `vd`, thêm 2026-12-17) | `worlds/<w>/visual/shots-NN, keyframes-NN, style` |
| 23 | `vd_review` | Claude (default model) | CD duyệt shot/keyframe cả truyện (stage `vd_review`) | `RUN/reviews/vd_chN.json` |
| 24 | `vd_commit` | Code (Python) | Ghi shot/keyframe đã duyệt vào memory (stage `vd_commit`) | `memory version +1 mỗi chương` |
| 25 | `visual` | Code (Python) | Kiểm mỗi nhịp có shot | `visual.json` |
| 26 | `storyboard` | Code (Python) | Dựng storyboard và kiểm (sbcheck) | `storyboard.json` |
| 27 | `cine_vd` | Claude Sonnet | Visual Designer điền lớp điện ảnh từ khung code dựng sẵn | `cine/cine_chN.proposal.json` |
| 28 | `cine_review` | Claude (default model) | Creative Director duyệt lớp điện ảnh | `reviews/cine_chN.json` |
| 29 | `cine_commit` | Code (Python) | Ghi lớp điện ảnh vào memory | `visual/cine-0N.json` |
| 30 | `voiceover` | Claude Sonnet | Chọn lời dẫn bằng số vế câu; code dựng nguyên văn + vocheck | `video/voiceover.json` |
| 31 | `video` | Code (Python) | Ráp kịch bản video | `video/video.json` |
| 32 | `eval_ab` | Claude, người đọc lạnh | So sánh mù A/B với truyện trước (stage `eval_ab`, khi có --compare-with) | `RUN/eval/comparator.json` |
| 33 | `report` | Code (Python) | Báo cáo tóm tắt | `report.md` |
| 34 | `reporthtml` | Code (Python) | Dựng báo cáo HTML thực nghiệm (stage `reporthtml`) | `upload-g4/report/<w>/index.html` |
| 35 | `package` | Code (Python) | Đóng gói theo vai vào upload-g4/output | `package.json` |

## Ba cổng kiểm soát chất lượng

1. **Duyệt (review gate):** mọi thay đổi memory là một *proposal*; chỉ ghi được khi có review `approve` của Creative Director cùng `task_id` (`memory.py apply W P --review R --commit`). Tối đa 2 vòng sửa mỗi tài liệu.
2. **Kiểm bằng code:** schema, luật thế giới (h1–h4), ánh sáng, liên tục shot, `prose_check`, `sbcheck`, `cinelint`, `vocheck`, `cinecheck`.
3. **Người đọc lạnh:** agent mới, không thấy gì khác, đọc kịch bản (`script_read`) và văn xuôi (`readers`); so sánh mù A/B (`eval_ab`).

## Quy tắc cố định

- Memory là canon; văn đi theo memory. Agent chỉ ghi memory qua proposal + review.
- Văn thô của Qwen giữ nguyên trong `prose-raw/`; biên tập viên (stitcher) chỉ sửa dữ kiện, tối đa 1 câu nối mỗi chỗ ghép, mọi sửa ghi trong `stitch.json`.
- Không huấn luyện Qwen bằng lựa chọn/sửa của Claude (không distill).
- Chấm điểm và điều phối ở Claude; Qwen chỉ làm bước sản xuất (viết nháp).
- Chỉ thư viện chuẩn Python; không gói pip/npm mới; token HF chỉ để trong Colab Secrets.

## Chi phí đo được (run elder-thirty, 2026-12-17)

| Vai | Token Claude |
|---|---|
| sa_world | 204,566 |
| cd_outline | 193,887 |
| sa_outline_fix | 86,647 |
| sa_script | 124,209 |
| cd_script | 116,334 |
| sa_script_fix | 53,626 |
| script_reader | 141,379 |
| cd_script_fix | 58,782 |
| pick1 | 166,879 |
| stitch | 98,858 |
| eval_comparator | 72,194 |
| reader1 | 59,227 |
| reader2 | 60,513 |
| vd | 271,612 |
| cd_vd | 225,712 |
| vd_revise | 48,443 |
| cine_vd | 326,623 |
| cine_cd | 80,438 |
| cine_vd_revise | 9,878 |
| voiceover | 87,100 |
| **Tổng** | **2,486,907** |

# M1: memory thành canon, chạy thử trên văn writer đã viết (2026-12-15)

Mục tiêu: Story Architect, Visual Designer và Creative Director đọc và ghi memory theo `docs/role-contracts.md`. Chạy thử trên **văn writer đã có**: chương 1–2 truyện Hồ Chìm.

## Dùng lại đầu ra của writer: có

| Đầu ra writer đã có | Dùng vào |
|---|---|
| Chương 1 bản 2 (4 cảnh, đã sửa 7 cụm) và chương 2 (2 cảnh, đã sửa 18 chỗ sai sự thật) trong `upload-g4/tale-doc/` | **Story Architect bản 2** đọc văn đó, rút ra `script` (beat, thoại, hành động) cùng `time` và `light` cho 6 cảnh, rồi đưa các chi tiết hay vào memory (theo Q3) |
| Kịch bản và memory sau khi duyệt | **Visual Designer** viết shot và keyframe bằng chữ cho chương 1 → storyboard |
| Khoảng 300 bản nháp đã chấm (`runs/mere-v4`, `runs/morris-*`) | để dành cho M3 làm dữ liệu train; M1 không dùng |

Trong M1, cả ba role do **agent Claude** đóng, để làm **bản tham chiếu** và kiểm thử đường ống. Đây không phải baseline của Qwen; baseline Qwen là M2b.

## Việc làm

| # | Việc | File | Xong khi |
|---|---|---|---|
| 1 | Nạp `visual/` (style, shots-NN, keyframes-NN) vào world; thêm vào schema | `loader.py`, `schema.py`, `make_schema.py` | 4 thế giới vẫn đạt |
| 2 | `view story|visual <phạm vi>`: cắt phần memory mà role cần, kèm state | `authormem/canon.py`, CLI `view` | in được cho s1-2 |
| 3 | `apply`: kiểm proposal trên bản sao (schema + check); có review `approve` mới ghi; lưu `.history/vN/` và `log.jsonl` | `canon.py`, CLI `apply` | test: proposal hỏng bị chặn, proposal tốt được ghi, quay lại được |
| 4 | Phép kiểm hình ảnh: shot thuộc cảnh có thật; thực thể có mặt; beat có shot; sự kiện then chốt có trong script; trăng và mặt trời khớp `light` và `time`; shot thiếu nối tiếp; thứ tự giờ trong ngày | `authormem/visual.py`, gọi từ `validate` | test cho từng phép |
| 5 | Điền `state` cho keyframe từ state replay (look, vết thương, đồ cầm của từng thực thể) | `visual.py` | keyframe s1-4 có "torn left shoulder" |
| 6 | Ghép storyboard (code) ra JSON và Markdown | `visual.py`, CLI `storyboard` | bảng đọc được cho chương 1 |
| 7 | Chạy thử: Story Architect bản 2 trên chương 1–2 → duyệt → apply; Visual Designer chương 1 → duyệt → apply → storyboard | `runs/cine-m1/` | storyboard chương 1, 0 lỗi kiểm |
| 8 | Báo cáo: số vòng sửa, lỗi mà bộ kiểm bắt được, lỗi mà người duyệt bắt được | `upload-g4/agent-plan/m1-ket-qua.md` | gửi bạn bản tổng quan |

| 9 | **Truyện thứ hai (cách A):** chạy lại y nguyên quy trình 7 trên Weaver of Wending, không sửa code. Lời giao việc lấy từ mẫu chung `docs/role-briefs/` qua `scripts/fill_brief.py` | `runs/cine-weaver/` | 0 lỗi kiểm, storyboard chương 1; mọi chỗ phải sửa code đều được ghi lại là "chỗ dính truyện cũ" |

Đã sửa trước khi chạy: (1) lời giao việc thành mẫu có chỗ điền; (2) trường `speaks: false` thay cho việc dò chữ "no speech"; (3) từ chỉ trăng và mặt trời theo ngôn ngữ của truyện (`meta.lang`: en, vi).

## Không làm ở M1

Train, chọn model (M2a), chạy Qwen (M2b), Pipeline Lead.

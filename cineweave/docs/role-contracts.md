# Hợp đồng giữa các role (M0, bản nháp 1, 2026-12-15)

Phạm vi: CineWeave Release 1-mini, một thể loại (FANTASY), chỉ dùng chữ, không tạo ảnh.
Schema: `schema/memory.schema.json` (sinh bằng `scripts/make_schema.py`). Kiểm: `python3 memory.py schema WORLD` và `python3 memory.py check WORLD`.
Nguồn thiết kế: kế hoạch `upload-g4/agent-plan/ke-hoach-cineweave-x-memory.md`, cộng với hai thẻ đọc bài:
- MovieAgent: `study/kb-papers/papers/2503.07314/card.md`
- VideoDirectorGPT: `study/kb-papers/papers/2309.15091/card.md`

## 1. Luật chung cho mọi role

1. **Memory là canon.** Role đọc memory qua `view`, và chỉ ghi qua `proposal`. Không role nào sửa file memory trực tiếp.
2. **Proposal** dùng phong bì `$defs/proposal`. Phần `content.changes` gồm các thay đổi có kiểu (`$defs/change`). `content.set` và `content.add` dùng để thêm hoặc sửa mục (cảnh, shot, keyframe).
3. **Apply** (code, không phải LLM) làm theo thứ tự:
   1. Chép memory sang bản sao và áp proposal vào bản sao.
   2. Chạy `schema`, rồi `check`.
   3. Nếu có lỗi: trả proposal về role, kèm danh sách lỗi; tối đa 2 lần.
   4. Nếu không có lỗi: chuyển sang Creative Director.
   5. Được duyệt thì mới ghi thật vào memory, tăng `version`, và lưu vết (role, model, adapter, prompt, task).
4. Mỗi cách chia (chương → cảnh → beat → shot) phải ghi **lý do chia** (`split_reason`), và ghi các mã sự kiện mà phần đó bao phủ. Cả hai bài báo đều nhấn mạnh việc giữ lập luận để truy vết được.
5. Thực thể luôn được gọi bằng **mã** (`c_corvin`, `i_torch`, `sp_hutdoor`), không gọi bằng đại từ hay tên tự do. VideoDirectorGPT giữ nhất quán chính nhờ dùng chung mã thực thể.
6. **Trạng thái không bao giờ do model tự viết.** Trường `state` của keyframe và Character State Sheet đều do `state replay` cắt ra. Đây là chỗ hai bài báo không có: nhóm nhất quán của VideoDirectorGPT không đổi theo cốt truyện, còn MovieAgent không kiểm kế hoạch với trạng thái nhân vật.

## 2. Story Architect

| | Nội dung |
|---|---|
| **Đọc** | `view story <phạm vi>`: `journey`, `themes`, `threads`, `chapters`, các chặng trước, `state --before` cảnh đầu của phạm vi, cùng `rules` và `power` |
| **Ghi (bản 1: lập kế hoạch)** | chặng mới (`stage`): `trial`, `stakes`, các cảnh, sự kiện có `key`, `changes`; mỗi cảnh có `time` và `light` (S1). Viết **từng chặng một**, không sinh cả thế giới trong một lần |
| **Ghi (bản 2: sau khi có văn, theo Q3)** | đọc văn đã chọn của một chương; đề xuất (a) đưa vào memory các chi tiết hay do văn tạo ra, (b) `script[]` cho từng cảnh (beat, thoại theo mã người nói, hành động; S4), (c) sửa beat yếu |
| **Không được** | đổi luật cứng, đổi kết cục trong `journey.end` nếu không có revision request; viết keyframe hay shot |
| **Kiểm tự động** | `schema`; `check` (TRAVEL, USE_LIMIT, FORESHADOW, ARC_END, EVENT_LOAD, LOOK_INTRO, KNOWLEDGE…); mọi sự kiện then chốt phải có trong `script` của bản 2 |
| **Số đo** | số lỗi kiểm cho mỗi chặng; số vòng sửa; dàn bài bản 2 thắng bản 1 khi chấm mù (2 người đọc) |

## 3. Writer (giữ theo Q3)

| | Nội dung |
|---|---|
| **Đọc** | thẻ cảnh (`card --format train`), như hiện nay |
| **Ghi** | không ghi vào memory. Văn được lưu ở `runs/` và đi qua quy trình chấm và chọn hiện có |
| **Sau đó** | luật sửa sự thật (sửa nhẹ, giữ bản gốc); rồi Story Architect bản 2 đọc văn đó |

## 4. Scene & Visual Designer

| | Nội dung |
|---|---|
| **Đọc** | `view visual <cảnh>`: cảnh, `script`, `place` và `spot` kèm `layout` (S2), `look` và reference của thực thể (S9), `visual_style` (S3), `state --before` |
| **Ghi** | `shot[]` (S3): `beats`, `entities`, `size`, `angle`, `movement`, `duration_s`, `action`, `dialogue`, `split_reason`, `continuity_from_prev`. Rồi `keyframe[]` (S10): `composition` (thực thể, vùng, chiều sâu, tỉ lệ chiếm khung), `light`, `colour`, `mood`, `description`. Trường `state` để trống, vì code sẽ điền |
| **Không được** | đổi tình tiết; thêm thực thể không có trong cảnh; viết trạng thái |
| **Kiểm tự động (mới, làm ở M1)** | mỗi beat của `script` có ít nhất một shot; thực thể trong shot phải có mặt trong cảnh; ánh sáng trong keyframe không được trái `scene.light` (ví dụ không có trăng khi `moon: none`); `description` không được nói ngược `state` (trang phục, vết thương, đồ cầm); hai shot liền nhau phải có `continuity_from_prev`, và nếu đổi phía so với `layout.axis` thì phải nói rõ |
| **Số đo** | tỉ lệ beat có shot; số lỗi kiểm; người đọc chấm mù "dựng lại được cảnh trong đầu không" |

Lý do chọn `region` cùng `depth` cùng `share` thay vì chỉ ghi "ở giữa": VideoDirectorGPT báo cáo rằng khung có kích thước tốt hơn chỉ dùng điểm tâm, và điểm tâm còn kém hơn không có bố cục. Kết quả này đo trên video, chưa đo trên mô tả chữ.

## 5. Storyboard (code, không phải role)

`storyboard` (S11) được ghép từ `shot`, `keyframe` và `script` theo thứ tự cảnh của chương. Đầu ra là bảng Markdown đọc được. Không cần LLM, nên không có lỗi sinh.

## 6. Creative Director

| | Nội dung |
|---|---|
| **Đọc** | proposal, kết quả `schema` và `check`, đoạn memory liên quan; với văn thì đọc bản văn |
| **Ghi** | `review` (`$defs/review`): `decision` là approve, revise hoặc reject; `requests[]` gồm `target_role`, `artifact_id`, `issue`, `required_change` |
| **Rubric** | dựng từ các prompt chấm hiện có (`cham-mach-lac`, `doc-nguoc`, `cham-trong-ngu-canh`), tách theo role |
| **Không được** | tự sửa artifact; duyệt khi `check` còn lỗi cứng |
| **Luật vòng lặp** | tối đa 2 vòng revise cho mỗi artifact; quá thì báo người dùng |

## 7. Pipeline & Finishing Lead

Không làm ở Release 1-mini. Việc của role này (phiên bản, vết, manifest) do code orchestrator làm.

## 8. Những gì chưa có (việc của M1)

- Lệnh `view`, `propose`, `apply`, kèm phiên bản và vết.
- Các phép kiểm mới cho shot và keyframe (mục 4).
- Dữ liệu thật cho S1–S4, S9 trên thế giới Hồ Chìm (hiện chưa thế giới nào có `time`, `light`, `layout`, `script`, `shot`, `keyframe`).

## 9. Giới hạn của chứng cứ

- Cả hai bài báo đều do tác giả tự đánh giá hệ của mình. MovieAgent dùng 2 người chấm trên 10 phim (ablation 3 phim). VideoDirectorGPT phân tích lỗi bằng 1 chuyên gia trên 50 prompt.
- Không bài nào đo một kế hoạch **chỉ bằng chữ** như của mình. Các trường shot và keyframe ở đây là thiết kế của mình, có mượn từ hai bài, nhưng chưa được kiểm.

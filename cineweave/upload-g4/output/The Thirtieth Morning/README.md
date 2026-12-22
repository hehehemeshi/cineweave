# The Thirtieth Morning

Gói kết quả của pipeline CineWeave cho thế giới `elder-thirty` (memory v3). Mỗi thư mục là sản phẩm của một vai.

| Thư mục | Vai | Có gì |
|---|---|---|
| 00-thanh-pham | (sản phẩm cuối) | truyen.md; video-script.md (đọc) và .json (đưa vào công cụ dựng video) |
| 01-story-architect | Story Architect (Claude) | thế giới, dàn ý, kịch bản theo nhịp |
| 02-creative-director | Creative Director (Claude) | nhận xét duyệt dàn ý / kịch bản / hình |
| 03-writer-qwen | Writer (Qwen 14B + LoRA Morris) | văn gốc Qwen từng cảnh, trước khi nối |
| 04-editor | Picker + Stitcher (Claude) | đoạn nào chọn bản nào, viết lại; chỗ nối và sửa dữ kiện |
| 05-visual-designer | Visual Designer (Claude) | phong cách hình, danh sách shot, storyboard từng chương |
| 06-danh-gia | Người đọc độc lập + báo cáo | điểm, lỗi, chi phí |
| 07-san-xuat | Gói sản xuất video AI (code) | Elements và ảnh tham chiếu, các lần sinh ≤15 s, prompt cho Kling 3.0 và Seedance 2.0, danh sách dựng, chi phí |
| 08-bao-cao-thuc-nghiem | Báo cáo thực nghiệm (code + Claude) | bao-cao.html: mọi bước chạy có minh hoạ và phần Eval (mở bằng trình duyệt); kết quả so sánh mù A/B; nhận định |

Video: 82 shot, khoảng 20 phút, 961 chữ lời dẫn.

## Số liệu

- Prose readers: 6.0, 6.0 /10 (mean 6.0)
- Units without a clean pick: none
- Stitcher: 4 seam edits (1 added sentences), 25 fact fixes, left: 8
- Claude tokens: 2,486,907 of 2,600,000 (sa_world 204,566, cd_outline 193,887, sa_outline_fix 86,647, sa_script 124,209, cd_script 116,334, sa_script_fix 53,626, script_reader 141,379, cd_script_fix 58,782, pick1 166,879, stitch 98,858, eval_comparator 72,194, reader1 59,227, reader2 60,513, vd 271,612, cd_vd 225,712, vd_revise 48,443, cine_vd 326,623, cine_cd 80,438, cine_vd_revise 9,878, voiceover 87,100)
- Tale: upload-g4/tale-doc/elder-thirty.md
- Cinematic coverage: 1 Cảm xúc 100%, 1 Khuôn mặt 100%, 2 Diễn xuất 94%, 3 Trang phục 100%, 4 Bối cảnh / đạo cụ 100%, 5 Thời tiết / không khí 100%, 6 Ánh sáng + màu 100%, 7 Ống kính / độ sâu trường ảnh 100%, 9 Âm thanh 100%, 10 Chuyển cảnh 100%
- Video script: 82 shots, 1225.0 s, 961 voice-over words -> upload-g4/video/elder-thirty/video-script.md


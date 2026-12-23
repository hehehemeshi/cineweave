# The Unpaid Loaf

Gói kết quả của pipeline CineWeave cho thế giới `unpaid-loaf-2` (memory v5). Mỗi thư mục là sản phẩm của một vai.

| Thư mục | Vai | Có gì |
|---|---|---|
| 00-thanh-pham | (sản phẩm cuối) | truyen.md (tiếng Anh); truyen-vi.md nếu có (bản dịch tiếng Việt); video-script.md (đọc) và .json (đưa vào công cụ dựng video) |
| 01-story-architect | Story Architect (Claude) | thế giới, dàn ý, kịch bản theo nhịp |
| 02-creative-director | Creative Director (Claude) | nhận xét duyệt dàn ý / kịch bản / hình |
| 03-writer-qwen | Writer (Qwen 14B + LoRA Dunsany) | văn gốc Qwen từng cảnh, trước khi nối |
| 04-editor | Picker + Stitcher (Claude) | đoạn nào chọn bản nào, viết lại; chỗ nối và sửa dữ kiện |
| 05-visual-designer | Visual Designer (Claude) | phong cách hình, danh sách shot, storyboard từng chương |
| 06-danh-gia | Người đọc độc lập + báo cáo | điểm, lỗi, chi phí |
| 07-san-xuat | Gói sản xuất video AI (code) | Elements và ảnh tham chiếu, các lần sinh ≤15 s, prompt cho Kling 3.0 và Seedance 2.0, danh sách dựng, chi phí |
| 08-bao-cao-thuc-nghiem | Báo cáo thực nghiệm (code + Claude) | bao-cao.html: mọi bước chạy có minh hoạ và phần Eval (mở bằng trình duyệt); kết quả so sánh mù A/B; nhận định |

Video: 81 shot, khoảng 24 phút, 1528 chữ lời dẫn.

## Số liệu

- Prose readers: 7.0, 8.0 /10 (mean 7.5)
- Units without a clean pick: none
- Stitcher: 1 seam edits (1 added sentences), 190 fact fixes, left: 4
- Claude tokens: 5,247,511 of 5,200,000 (carried_over 2,381,360, sa_world 209,675, cd_outline 176,195, reader_guess 79,405, sa_script 56,743, cd_script 76,338, script_reader 96,624, pick1 402,977, stitch 288,275, readers 333,938, vd 415,637, translate 123,771, vd_review 153,191, voiceover 97,002, cine_vd 356,380)
- Tale: upload-g4/tale-doc/unpaid-loaf-2.md
- Cinematic coverage: 1 Cảm xúc 100%, 1 Khuôn mặt 100%, 2 Diễn xuất 100%, 3 Trang phục 100%, 4 Bối cảnh / đạo cụ 100%, 5 Thời tiết / không khí 100%, 6 Ánh sáng + màu 100%, 7 Ống kính / độ sâu trường ảnh 100%, 9 Âm thanh 100%, 10 Chuyển cảnh 100%
- Video script: 81 shots, 1465.0 s, 1528 voice-over words -> upload-g4/video/unpaid-loaf-2/video-script.md


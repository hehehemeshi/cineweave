# Đề xuất thay đổi memory từ nghiên cứu (2026-12-12)

**Đã làm trong code (2026-12-12):** mục 1, 2, 3 (hồi tưởng), 4 (sổ mạch dở), 5 (trường truy nguồn, chờ kho văn),
6 (lọc theo điểm nhìn, ngân sách độ dài), 7a (mục tiêu thế lực, tuỳ chọn), 8 (lệnh tra lịch sử), 9, 10, 11, 12 (cảnh
báo báo trước), 13 (gợi tả cảnh qua tâm trạng), 14, 15, 16 (danh tiếng và bản chất). Không làm: 7 (nhánh giả định)
và 18 (bảng xếp hạng), vì bằng chứng. Để sau: 17 (chức vị, minh chủ), chờ kho văn. Xem README.

Mức tin:
- **Bài báo:** tác giả tự báo cáo; đã đọc kỹ phần phương pháp, kết quả, giới hạn; số liệu đã qua bộ kiểm trích dẫn.
- **Lý thuyết:** định nghĩa, không có số đo.
- **Ghi chú:** sách, blog, luận văn; không nạp được vào knowledge base.

## 1. Thay đổi cấu trúc

Cột "Đề xuất" ghi loại thay đổi trong ngoặc khi rõ: thêm trường, thêm phép kiểm, hay tái cấu trúc.

| # | Thay đổi | Phần memory | Nguồn và bằng chứng | Mức tin | Đề xuất |
|---|---|---|---|---|---|
| 1 | **Niềm tin riêng của từng nhân vật, kể cả niềm tin sai.** Mỗi niềm tin gắn với một sự thật và cách biết (tự thấy, nghe kể, suy ra), ở cảnh nào. Niềm tin sai xuất hiện tự nhiên khi nhân vật không chứng kiến một thay đổi | Ma trận hiểu biết | NarraWorld: bỏ phần niềm tin thì điểm tổng LSGC giảm từ 90,24 xuống 86,04, điểm TMAS từ 83,01 xuống 80,40. Mức giảm LSGC (4,2) lớn hơn dao động giữa các lần chạy (2,59); mức giảm TMAS (2,6) thì không, và TMAS không báo dao động. Giám khảo là LLM, chỉ khớp vừa phải với người (ρ = 0,55) | Bài báo, trung bình | Làm (tái cấu trúc ma trận hiểu biết) |
| 2 | **Người đọc là một "người biết" riêng.** Mỗi cảnh ghi điều gì được tiết lộ cho người đọc; thẻ cảnh cho writer biết người đọc đã biết gì, nhân vật nào chưa biết. "Bí ẩn" là điều người đọc chưa khẳng định cũng chưa phủ định được | Ma trận hiểu biết, cảnh | Bài lý thuyết 2103.12872 (định nghĩa); NarraWorld có lọc theo "trạng thái tiết lộ" nhưng không giải thích | Lý thuyết | Làm |
| 3 | **Tách thời điểm xảy ra khỏi thứ tự kể.** Cảnh có thể là hồi tưởng; trạng thái tính theo thời điểm xảy ra, còn hiểu biết của người đọc tính theo thứ tự kể | Hành trình, chương, lịch | Bài lý thuyết 2103.12872 (fabula và discourse); NarraWorld ghi cả "vị trí trong lời kể" lẫn mốc thời gian cho mỗi đoạn | Lý thuyết | Làm, sau 1 và 2 |
| 4 | **Mạch dở có trạng thái:** mở, đang tiến, bị chặn, đã giải quyết | Sổ cài cắm, câu hỏi mở, tuyến truyện | NarraWorld (góc nhìn D); không có thí nghiệm bỏ riêng phần này | Bài báo, yếu | Làm, gộp ba sổ hiện có thành một |
| 5 | **Truy nguồn:** mỗi mục memory rút từ tác phẩm giữ đoạn văn gốc làm bằng chứng | Bước rút khuôn từ tác giả | NarraWorld làm việc này, nhưng không có thí nghiệm nào đo riêng phần truy nguồn. Thí nghiệm bỏ phần gom sự kiện thành cảnh, tuyến, cốt truyện (90,24 xuống 81,05) là về việc gom, không phải truy nguồn | Bài báo, yếu | Làm khi có kho văn (thêm trường), vì cần để duyệt memory rút từ tác phẩm |
| 6 | **Thẻ cảnh lọc theo nhân vật điểm nhìn và theo ngân sách độ dài** | Thẻ cảnh | NarraWorld lọc theo thời điểm, tiết lộ, điểm nhìn, rồi gói vào 4.000–12.000 token; không công bố cách xếp hạng hay cắt. Không có thí nghiệm đo riêng việc lọc theo điểm nhìn; con số 0,315 xuống 0,185 là của việc cho bước lập kế hoạch xem trước memory | Bài báo, yếu | Làm phần lọc theo điểm nhìn (thêm phép lọc khi cắt thẻ); phần ngân sách để sau |
| 7a | **Thế lực có mục tiêu và tiến độ,** tiến lên cả khi nhân vật chính không có mặt (đồng hồ thế lực) | Thế lực | Chỉ có bình luận blog về game nhập vai Blades in the Dark; chưa đọc sâu | Yếu | Chưa quyết; cần đọc thêm hoặc bạn chọn |
| 7 | Nhánh giả định (các diễn biến có thể xảy ra) | Mới | NarraWorld: bỏ phần này chỉ giảm 1,50 điểm, nhỏ hơn mức dao động giữa các lần chạy (2,59) | Bài báo, yếu | Chưa làm |
| 8 | Sự thật có thời hạn hiệu lực, giữ lịch sử thay vì ghi đè | Bảng trạng thái | NarraWorld đóng khoảng hiệu lực cũ, mở bản ghi mới. Cách chạy lại theo cảnh của ta cho trạng thái tại một thời điểm, nhưng chưa trả lời được "điều này đúng từ cảnh nào đến cảnh nào"; tôi chưa kiểm | Bài báo | Kiểm xem có cần không: thêm lệnh tra lịch sử một sự thật từ dữ liệu chạy lại |

DOME (2024) không thêm được gì mới cho memory. Memory của họ là bộ bốn chữ tự do kèm số chương, chỉ ghi thêm, không có kiểu. Bộ dò mâu thuẫn chạy sau khi viết và chưa được đo độ khớp với người. Con số "giảm 87,61% mâu thuẫn" là so với một bản rút gọn còn kém hơn model gốc; so với model gốc chỉ giảm 15,2%. Bài học: giữ phép kiểm cứng trước khi viết và giữ bản ghi có kiểu.

## 2. Thay đổi từ lý thuyết sáng tác

| # | Thay đổi | Phần memory | Nguồn | Mức tin | Đề xuất |
|---|---|---|---|---|---|
| 9 | **Mỗi cảnh xoay một giá trị.** Ghi tên giá trị (lòng tin, mạng sống, danh dự...) và dấu lúc mở cảnh, lúc đóng cảnh (dương, âm, cả hai). Cảnh báo khi hai dấu giống nhau, vì theo McKee cảnh đó "không có gì đáng kể xảy ra" | Cảnh | Trang của McKee: định nghĩa cảnh và phép thử đầu/cuối. Trang không nói gì về nối với chủ đề; ý đó trong bản trước của tôi lấy từ bản tóm tắt, nay bỏ | Ghi chú, nguồn gốc | Làm; thay cho cảm xúc vào/ra hoặc đứng cạnh nó |
| 10 | **Võ công có ba loại ràng buộc:** giới hạn (không làm được gì), điểm yếu (kẻ thù khai thác được), cái giá (đã có) | Võ công | Bài viết của Sanderson trên trang của ông | Ghi chú, nguồn gốc | Làm |
| 11 | **Võ công trả lời ba câu của Sanderson:** có được bằng cách nào (đã có), lấy sức từ đâu, dùng được bao lâu và cần vật gì (đã có binh khí) | Võ công | Như trên | Ghi chú | Làm phần "lấy sức từ đâu" và "dùng được bao lâu" |
| 12 | **Võ công dùng để giải quyết cao trào phải được người đọc thấy trước.** Kiểm: lần đầu một môn quyết định thắng bại thì người đọc phải đã thấy nó ở cảnh trước | Võ công, hiểu biết của người đọc | Sanderson nói luật thứ nhất là về "báo trước khi dùng phép để giải quyết vấn đề"; tôi chưa đọc bài gốc của luật này | Ghi chú, yếu | Làm sau mục 2 |
| 13 | Thẻ cảnh gợi chi tiết bối cảnh hợp tâm trạng nhân vật điểm nhìn | Thẻ cảnh | Khoá học viết truyện trong knowledge base: tâm trạng chi phối cách tả cảnh (`fof-m6-03`) | Khoá học nói | Làm nhỏ |

## 3. Thay đổi từ thể loại kiếm hiệp

Nguồn: luận văn thạc sĩ về nữ hiệp trong truyện Kim Dung (Đại học Victoria, 2017), bài luận năm 1957 của Kim Dung về tiêu chuẩn phê bình, phần mở đầu sách của Trần Bình Nguyên (Cambridge). Luận án ở UC không tải được vì sandbox chặn trang.

| # | Thay đổi | Phần memory | Nguồn | Mức tin | Đề xuất |
|---|---|---|---|---|---|
| 14 | **Sổ ân oán hai chiều:** báo ân (trả ơn) và báo thù, mỗi món ghi báo cho ai (gia đình, bạn, sư môn, lẽ phải) | Ma trận quan hệ | Luận văn: báo thù đối lập với báo ân; báo thù là động lực thường gặp của truyện võ hiệp; nữ hiệp và nam hiệp báo thù cho những người khác nhau | Ghi chú | Làm. Hiện ta chỉ có "nợ" |
| 15 | **Truyền thừa:** môn võ học từ sư phụ, gia truyền hay bí kíp; có môn chỉ truyền cho người giữ chức (chưởng môn); luyện sai có thể hoá điên | Võ công | Luận văn, qua tóm tắt truyện Kim Dung (Cửu Âm Chân Kinh, bí mật chỉ truyền giữa các đời chưởng môn Nga Mi) | Ghi chú, ví dụ | Làm |
| 16 | **Danh chính/tà tách khỏi bản chất:** thế lực và nhân vật có tiếng chính hay tà trong giang hồ, tách khỏi việc thực sự tốt hay xấu | Thế lực, nhân vật | Kim Dung, qua luận văn: "những nhân vật gọi là chính phái không chính phái lắm" | Ghi chú | Làm |
| 17 | Chức vị trong phái, người kế vị, minh chủ võ lâm | Thế lực | Ví dụ trong luận văn; Wikipedia | Ghi chú, yếu | Để sau, chờ kho văn |
| 18 | Bảng xếp hạng cao thủ | Thứ bậc | Chỉ có blog và Wikipedia; hai nguồn học thuật đã đọc không nói đến | Yếu | Chưa làm; kiểm lại trên tác phẩm của tác giả |

**Một lời cảnh báo từ chính Kim Dung (1957):** ông xếp cách xưng hô theo vai vế và quan hệ giữa các phái vào loại chi tiết kỹ thuật, không phải phần quan trọng của tiểu thuyết võ hiệp. Ông coi nhân vật là thành tựu nghệ thuật quan trọng nhất, và cốt truyện phải đi theo tính cách nhân vật. Vì vậy nên ưu tiên mục 1, 9, 14 (bên trong nhân vật và giữa các nhân vật) hơn mục 17, 18 (cấu trúc phái).

## 4. Đối chiếu với dự đoán trước khi đọc

| Dự đoán trước khi đọc | Sau khi đọc |
|---|---|
| Niềm tin riêng, kể cả niềm tin sai | Đứng vững, có số đo |
| Sự thật có thời hạn hiệu lực (DOME) | DOME chỉ gắn số chương; NarraWorld làm đúng ý này nhưng ta đã có tương đương |
| Tách thứ tự xảy ra và thứ tự kể | Đứng vững về lý thuyết; thêm ý mới là người đọc như một người biết |
| Mỗi cảnh xoay một giá trị, nối với chủ đề | Phần xoay giá trị đứng vững; phần nối chủ đề không có trên trang gốc, bỏ |
| Giới hạn và điểm yếu của võ công | Đứng vững; thêm ba câu hỏi và luật báo trước |
| Đồng hồ thế lực | Chưa đọc sâu; vẫn ở mức blog; giữ trong bảng ở mục 7a, chưa quyết |
| Chính/tà, phái, kế vị, xếp hạng | Chính/tà đứng vững nhưng theo nghĩa danh tiếng khác bản chất; xếp hạng không có nguồn học thuật |
| Thẻ cảnh theo ngân sách | Có, nhưng bài báo không công bố cách cắt |
| Truy nguồn về đoạn văn gốc | Đứng vững, có số đo |
| Không dự đoán | Mới: ân oán hai chiều, truyền thừa, mạch dở có trạng thái, cảnh báo của Kim Dung |

## Nguồn

- NarraWorld: arXiv 2609.32401, thẻ ở `study/kb-papers/papers/2609.32401/card.md`
- DOME: arXiv 2412.13575, thẻ ở `study/kb-papers/papers/2412.13575/card.md`
- Towards a Model-Theoretic View of Narratives: arXiv 2103.12872, thẻ ở `study/kb-papers/papers/2103.12872/card.md`
- McKee: https://mckeestory.com/do-your-scenes-turn/
- Sanderson: https://brandonsanderson.com/sandersons-second-law/ và https://www.brandonsanderson.com/blogs/blog/guide-to-sandersons-laws-of-magic-lecture-notes
- Kim Dung, 1957 (bản dịch tiếng Anh): https://wuxiawanderings.substack.com/p/jin-yongon-the-critical-standards-of-wuxia-fiction
- Yin-Jen Chen, Roaming Nüxia, Đại học Victoria, 2017: https://dspace.library.uvic.ca/server/api/core/bitstreams/12a07524-0337-4af8-adc4-8ca3d18ba5ad/content
- Trần Bình Nguyên, The Development of Chinese Martial Arts Fiction, phần mở đầu: https://assets.cambridge.org/97811070/69886/excerpt/9781107069886_excerpt.pdf

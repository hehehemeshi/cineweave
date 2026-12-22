# Viết thử 3 cảnh mới bằng dunsany-qwen3-14b (2026-12-22)

Thẻ tự soạn, không lấy từ sách Dunsany. L4, 4-bit, 5 bản nháp mỗi thẻ; model gốc 1 bản mỗi thẻ.

- Delta gộp 15 bản (6.066 từ): Dunsany 0,592, Morris 0,781, Pyle 0,807, Cabell 0,934. Cảnh để dành trước đó: 0,468.
- So cùng cỡ chữ, hai cảnh đầu (650-1.000 từ): model gốc 0,876; đã train 0,834 đến 1,028; văn thật cỡ 900-1.260 từ 0,750 đến 0,994. Bài quá ngắn, số đo KHÔNG phân biệt được trước và sau khi train.
- Không chép cụm 8 từ nào từ văn Dunsany.
- Độ dài so với thẻ: hàng rào 81%, ngày ngắn nhất 59%, ghế trống 73%.
- Cảnh cầu: 5/5 bản giữ được việc không ai nói lời nào. Chỉ 2/5 trao đúng găng (bản 3 và 4).
- Đọc tay (một người đọc, tính cả lỗi nhỏ): 12/15 bản có ít nhất một chỗ sai thẻ hoặc tự mâu thuẫn.
  Dùng được: hàng rào bản 2, ngày ngắn nhất bản 3, ghế trống bản 2.
- Lỗi nặng: ghế trống bản 1 (ao đóng băng hết rồi không ao nào đóng băng); hàng rào bản 1 (khách "về nước Anh");
  ngày ngắn nhất bản 1 viết lố sang tựa chương mới.
- Văn bám sát chữ trong thẻ, ít chi tiết riêng: thẻ nghèo thì văn nghèo.
- Model gốc: cảnh ghế trống lặp một từ hàng trăm lần; hai cảnh kia sáo và chèn lời giảng ý nghĩa.

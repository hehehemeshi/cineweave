# Brief: người ra đề (bộ câu hỏi đánh giá truy hồi)

Viết `memory/evalset.json`: 60 câu hỏi mà một người đang vẽ sẽ hỏi memory, kèm đáp án là id mục tầng 2 hoặc 3.

```json
[{"q": "làm sao để bóng đổ trên da không bị xám bẩn", "gold": ["sk:shadow-hue-shift"], "lang": "vi", "type": "paraphrase"}]
```

- Đọc `memory/tier2_semantic.json` để biết có những mục nào. **Không** chạy `python -m mem3 query/search`:
  đề không được ra theo thứ máy trả về.
- Câu hỏi viết theo việc cần làm, bằng lời của người vẽ; **không chép tiêu đề hay cụm từ đặc trưng của thẻ**.
- 30 câu tiếng Việt, 30 câu tiếng Anh. Chia loại: 25 `paraphrase` (hỏi đúng một kỹ năng bằng lời khác),
  20 `task` (một việc cần 2–4 kỹ năng, đều ghi vào `gold`), 15 `prereq` (hỏi một việc mà đáp án gồm cả kỹ năng phải
  biết trước hoặc nguyên lý đứng sau, theo cạnh `requires`/`mentions` trong đồ thị).
- Mỗi id trong `gold` phải có thật. Mỗi mảng (blender-gp, sketch, color, animation, scene) ít nhất 8 câu.

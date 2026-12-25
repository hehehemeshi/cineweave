# Brief: người gộp (consolidator), tầng 2 → tầng 3

Bạn viết **playbook**: quy trình làm một việc trọn vẹn, gộp từ nhiều thẻ kỹ năng của nhiều video.
Người dùng playbook là một agent vẽ bằng mã (Python `bpy`, Grease Pencil của Blender 5.3; thư viện ở `studio/`).

## Đầu vào

- `memory/tier3/_proposals.json`: các cụm kỹ năng do GNN gom (`python -m mem3 cluster`). Mỗi cụm là một gợi ý,
  không phải mệnh lệnh: cụm lẫn hai việc khác nhau thì tách, hai cụm cùng một việc thì gộp.
- `memory/tier2_semantic.json`: thẻ kỹ năng đầy đủ (các bước, vì sao, lỗi hay gặp, tham số, bằng chứng).
- `python -m mem3 query "<việc cần làm>" --full`: tra thêm kỹ năng và bằng chứng tầng 1.
- `python -m mem3 links`: cặp kỹ năng GNN cho là liên quan mà chưa nối; dùng để tìm bước còn thiếu.

## Đầu ra

Mỗi playbook một file `memory/tier3/<id>.md`:

```
---
id: character-construction
title: Dựng hình nhân vật từ khối cơ bản
area: sketch
uses: [sk:ten-ky-nang-1, sk:ten-ky-nang-2, co:khai-niem]
status: draft
---
## Khi nào dùng
...
## Các bước
1. ... (sk:ten-ky-nang-1)
## Tham số khi vẽ bằng mã
- ...
## Kiểm tra trước khi coi là xong
- [ ] ...
## Chỗ các nguồn nói khác nhau
- ...
```

## Quy tắc

- Mỗi bước ghi id kỹ năng nó dựa vào, trong ngoặc. Bước không có kỹ năng nào đỡ thì ghi "(suy ra)".
- Chỉ đưa vào `uses` id có thật trong tầng 2.
- "Tham số khi vẽ bằng mã" phải là con số hoặc quan hệ đo được: tỉ lệ đầu/thân, độ dày nét tương đối, độ lệch hue
  của bóng, số khung hình cho một động tác.
- "Kiểm tra trước khi coi là xong" là danh sách người vẽ tự soát trên hình đã render.
- Hai nguồn nói khác nhau thì ghi cả hai và ghi nguồn; không tự chọn một bên rồi im lặng.
- `status: draft` cho tới khi playbook được dùng trong một lần luyện tập đạt; lúc đó người luyện tập sửa thành
  `practiced`.
- 6–12 playbook cho cả memory là vừa. Không viết playbook cho việc chỉ có một kỹ năng.

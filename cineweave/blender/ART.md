# Quy cách tranh và prompt (s1-1)

Tranh sinh **một lần** cho mỗi mục dưới đây, lưu vào `art/`, rồi dùng lại. Các gợi ý về công cụ là đề xuất,
chưa được chạy thử trên máy nào.

## Câu phong cách (dán nguyên văn vào MỌI prompt)

> classic European fairy-tale picture-book illustration, pen-and-ink line with transparent watercolour washes,
> in the manner of early 20th-century Grimm and Andersen editions, muted earthy palette of moss green, ochre,
> slate grey and faded blue, soft paper texture, delicate hatching in the shadows, hand-drawn, no photorealism,
> no 3D render, no text

## A. Tranh nền (4 tấm cho s1-1)

Đầu vào điều khiển: `layout/s1-1/<shot>/bg_line*.png` (lineart) và `bg_depth*.png` (depth). Tranh phải **không có người**.
Vẽ rộng hơn khung hình khoảng 20% mỗi chiều (outpaint) để còn chỗ lia và đẩy máy. Cỡ đề nghị: 2400×1350 trở lên.

| File | Khung điều khiển | Nội dung (thêm sau câu phong cách) |
|---|---|---|
| `art/bg/s1-1_sh1.png` | `sh1/bg_line_a.png` | high wide view of a small clearing at the edge of an old wood, wet spring grass after rain, a round mossy stone well under an old elder tree in young leaf, a low grey field-stone cottage with a turf roof and a thread of chimney smoke, dark wall of the wood on the right, a pale road on the left, mild afternoon light, no people |
| `art/bg/s1-1_sh2.png` | `sh2/bg_line.png` | eye-level view across wet grass to a mossy stone well and flat stone seat under an old elder tree, wooded hills behind, corner of a stone cottage at the right edge, pale road low on the left, mild afternoon light, no people |
| `art/bg/s1-1_sh3.png` | `sh3/bg_line_a.png` | the front of a low grey field-stone cottage with a turf roof, open dark doorway with a plain oak door-post, dark wood behind, wet grass and a worn path in front, afternoon light, no people |
| `art/bg/s1-1_sh4.png` | `sh4/bg_line.png` | looking down on wet spring grass with small white flowers, the foot of an elder trunk and a few mossy well stones at the top edge, soft afternoon light, no people |

Nếu muốn có thị sai (parallax), tách mỗi tấm thành 3 lớp PNG nền trong suốt: `_far` (trời, đồi), `_mid` (rừng, nhà, cây),
`_near` (cỏ, đá tiền cảnh). Không tách cũng được; khi đó máy chỉ lia và đẩy trên một tấm.

## B. Tranh nhân vật (cắt rời, nền trong suốt)

Mỗi tấm là **một dáng nguyên người**, nền trắng trơn rồi xoá nền thành PNG trong suốt. Cỡ: cạnh dài 1500 px trở lên.
Hướng nhìn và cỡ trong khung lấy từ `layout/s1-1/<shot>/figures*.json` và `blockout*.png`.
Để giữ một nhân vật giống nhau giữa các dáng: sinh dáng đầu tiên, rồi dùng nó làm ảnh tham chiếu cho các dáng sau.

Mô tả cố định lấy nguyên văn từ `outputs/the-thirtieth-morning/07-san-xuat/elements.md`.

| File | Dùng ở | Dáng (thêm sau mô tả cố định và câu phong cách) |
|---|---|---|
| `art/ch/gerwin-1_stand.png` | sh2 | standing three-quarter view facing left, calm and watchful, right hand lowered to rest on a dog's neck, full body, plain white background |
| `art/ch/gerwin-1_look.png` | sh2 | same pose, head turned further left toward the road, full body, plain white background |
| `art/ch/fell-1_sit.png` | sh2 | great rough-coated grey wolfhound, torn left ear, red leather collar with a brass ring, sitting, ears up, head turned left, full body, plain white background |
| `art/ch/dale-wife_carry.png` | sh2 | a dale-wife in a plain brown gown and white kerchief walking to the right, carrying a small sick boy in her arms, his head on her shoulder, full body, plain white background |
| `art/ch/ermyn-1_walk.png` | sh3 | walking toward the viewer, a small dark wooden cup with a silver rim in her left hand, medium shot from the knees up, plain white background |
| `art/ch/ermyn-1_beckon.png` | sh3 | same view, free right arm raised to beckon, lips parted in speech, plain white background |
| `art/ch/s1-1_sh4_group.png` | sh4 | seen from above: Ermyn kneeling at the right in profile, her right palm laid flat on the chest of a small boy with a flushed face and blue lips, who lies in the arms of his kneeling mother in a brown gown and white kerchief; the wooden cup in Ermyn's left hand; plain white background |
| `art/ch/s1-1_sh4_group_up.png` | sh4 | same picture, Ermyn's face lifted toward the mother, lips parted in speech |

Chuyển động ở bước ghép: nhân vật trượt, nhún nhẹ theo bước, đổi dáng (ví dụ `walk` → `beckon`), chớp mắt và miệng
đóng mở bằng lớp vẽ đè nhỏ; máy lia và đẩy chậm. Đây là kiểu "sách tranh chuyển động", không phải diễn hoạt từng khung.

## Gợi ý cho model ảnh local

- Cần một model có điều khiển theo nét và độ sâu (ControlNet lineart + depth) cho tranh nền.
- Cần một cách giữ nhân vật nhất quán theo ảnh tham chiếu (model sửa ảnh theo tham chiếu, hoặc LoRA riêng cho nhân vật).
- Cần một công cụ xoá nền cho tranh nhân vật.
- Model nào chạy được tuỳ vào bộ nhớ GPU của máy; phần này phải kiểm tra trên máy thật.

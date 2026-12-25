# Chiếc khăn ấm

Phim ngắn 2D, 36 giây, dọc 9:16, 24 hình mỗi giây. Không lời thoại. Mã dựng: `short.py`.

**Một câu:** đêm Giáng Sinh, một cô bé cho người tuyết đang run chiếc khăn của mình.

**Nhân vật:** Sao (hồ sơ `memory/cast/characters/sao.json`), bộ mùa đông `winter`, từ cảnh 6 là `winter_noscarf`.
Người tuyết nhỏ (hồ sơ `memory/cast/props/snowman.json`).

**Nơi chốn:** con đường tuyết ngoài rìa làng, đêm có trăng, tuyết rơi nhẹ. Một cột đèn vàng; dưới đèn là người tuyết.

**Màu:** mở đầu lạnh (xanh đêm, ánh trăng). Càng tới gần cột đèn, Sao càng ấm lên. Chiếc khăn xanh ngọc là vật duy nhất
đổi chủ, nên nó phải nổi trên cả áo đỏ của Sao lẫn thân trắng của người tuyết.

| # | Khung | Dài | Cỡ cảnh, máy quay | Chuyện gì xảy ra | Biểu cảm của Sao |
|---|-------|-----|-------------------|------------------|------------------|
| 1 | 1–108 | 4,5 s | Toàn cảnh, máy trôi chậm sang phải. Chữ tựa "Chiếc khăn ấm". | Sao đi vào từ bên trái, để lại dấu chân trên tuyết. | vui |
| 2 | 109–216 | 4,5 s | Trung cảnh, máy đi theo rồi tiến nhẹ. | Sao đi chậm lại, đứng sững: nhún, chớp mắt, bật người, hai tay co lên. | vui → ngỡ ngàng → lo |
| 3 | 217–276 | 2,5 s | Trung cảnh người tuyết. | Người tuyết nhỏ dưới cột đèn, miệng than cong xuống, run; một cơn gió tạt tuyết ngang qua. | (không có Sao) |
| 4 | 277–360 | 3,5 s | Hai nhân vật, máy đứng yên. | Sao bước lại gần, dừng cạnh người tuyết, cúi nhìn; tay đưa lên chiếc khăn của mình. | lo |
| 5 | 361–420 | 2,5 s | Cận mặt Sao, tiến rất nhẹ. | Nghĩ một nhịp, chớp mắt, mỉm cười, gật đầu, kéo đầu khăn ra. Cắt giữa động tác. | lo → dịu dàng, quyết định |
| 6 | 421–540 | 5 s | Hai nhân vật, hơi chặt hơn cảnh 4. | Sao cúi thắt khăn cho người tuyết, lùi tay lại, chắp tay nhìn. Người tuyết hết run, chớp mắt, miệng cong lên thành nụ cười, má hồng, hai tay cành giơ lên, lấp lánh. | dịu dàng → vui → ngỡ ngàng → cười to |
| 7 | 541–612 | 3 s | Hai nhân vật. | Sao nhún lấy đà, nhảy lên reo, tiếp đất, cười khúc khích. Người tuyết nhún theo. | cười to |
| 8 | 613–744 | 5,5 s | Toàn cảnh, máy trôi nhẹ. | Sao vẫy chào, người tuyết vẫy lại; Sao lấy đà rồi chạy về nhà, ra khỏi khung bên phải. Gió của cô làm khăn người tuyết bay; nó vẫy theo. | vui → cười to |
| 9 | 745–864 | 5 s | Tiến chậm vào người tuyết. Chữ "Giáng Sinh an lành". | Người tuyết đứng dưới đèn với chiếc khăn, tuyết rơi, một ngôi sao lấp lánh. | (không có Sao) |

## Ghi chú dựng

- Hướng màn hình: Sao luôn đi từ trái sang phải; người tuyết quay mặt về bên trái, nên hai bên nhìn nhau qua mọi chỗ cắt.
- Chỗ cắt 5 → 6 nối bằng động tác: tay Sao đang kéo khăn ở cảnh 5, sang cảnh 6 tay đã ở cổ người tuyết.
- Mỗi lúc chỉ một thứ chuyển động mạnh: khi người tuyết đổi nét mặt thì Sao đứng yên chắp tay; khi Sao nhảy thì người
  tuyết chỉ nhún nhẹ.
- Mặt đổi dần trong vài khung và thường đi kèm một cái chớp mắt, không nhảy trong một khung.
- Chân: mọi bước đi và chạy dùng `motion.travel`, bàn chân trụ khoá trên mặt tuyết; dấu chân được ghi lại ở đúng chỗ
  bàn chân đặt xuống.

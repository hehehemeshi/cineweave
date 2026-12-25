# Thiết kế: sách tranh có lời kể Anh/Việt, "The Unpaid Loaf" (2026-12-23)

Bản thiết kế để duyệt. Chưa vẽ tranh, chưa sinh giọng. Đã có: truyện hai thứ tiếng, storyboard 81 cảnh quay, và bốn trang mẫu ở `runs/pipe-unpaid-loaf-2/book/pilot_pages.json`.
Giai đoạn C, D, E của `docs/ke-hoach-storybook-giang-sinh.md` được giữ; tài liệu này thêm lời kể và nhịp.

## 1. Nguyên tắc: giọng ấm, chuyện nhanh

Truyện đủ dài khoảng 5.650 từ, đọc hết mất gần 40 phút. Không giục người kể đọc nhanh; bỏ bớt câu để chuyện đi nhanh.

| Giữ ấm (giọng) | Giữ nhanh (chuyện) |
|---|---|
| Một người kể, nói gần, như kể cho một người nghe | Còn khoảng 4.290 từ Anh, chia năm tập ngắn |
| Anh 150–160 từ/phút; Việt khoảng 195 tiếng/phút (số thử, chỉnh bằng tai) | 50 trang, mỗi trang có một việc xảy ra làm đổi tình thế |
| Nghỉ 0,45 giây giữa câu, 1 giây khi lật trang | Không hình nào đứng yên quá 15 giây: trang dài thì đổi khung hoặc máy lia |
| Một chỗ lặng 2 giây: trang 7, sau "Không gì cả" | Không có hai trang trên 25 giây liền nhau; lời thoại chiếm từ 40% số từ |
| Đổi giọng nhẹ theo nhân vật, không đóng kịch | Mỗi trang dừng ở một câu hỏi hoặc một việc dở dang |

Luật lời: chỉ được **bỏ** câu hoặc mệnh đề, không viết lại. Bản Anh và bản Việt bỏ cùng một chỗ, nên dùng chung tranh. Không bỏ các câu gieo mầm: "How much is that?", nút thắt dở, bàn tay nhỏ, áo choàng đổi găng, "Nobody ever asked".

## 2. Năm tập, năm mươi trang

Sửa ngày 2026-12-23, sau khi có kết mới. Bản cắt đầu (36 trang, 2.100 từ) bỏ mất nhiều câu gieo mầm; bản này giữ khoảng 4.290 từ và chia năm tập ngắn, để mỗi lần nghe vẫn gọn. Lời từng trang: `runs/pipe-unpaid-loaf-2/book/pages.json`, cắt bằng `cut_pages.py`. Tranh `new-*` là cảnh "một năm sau", chưa có trong storyboard.

**Tập 1: Hai bàn tay trên tuyết**

| Trang | Việc xảy ra | Tranh lấy từ |
|---|---|---|
| 1 | Bức Tường tuyết mở ra, Corin bước qua lần đầu | s1-1-sh1 |
| 2 | Tay chàng vừa khít dấu tay lạ; chị kéo ra | s1-1-sh3 |
| 3 | "Với người ấy, khe cửa chỉ còn là tuyết" | s1-1-sh5 |
| 4 | Một bàn tay nhỏ, và một nút thắt dở | s1-1-sh7 |
| 5 | Tibb mặc cả với chính mình | s1-1-sh9 |
| 5b | Nến chịu chảy khi đã sòng phẳng | s1-1-sh9 |
| 6 | Maud cười nghiêng ngả vì bột mì | s1-2-sh3 |
| 7 | Ổ bánh nằm trong tay Corin | s1-2-sh5 |
| 8 | Gùi, ủng, áo đều không nhận; cửa sập | s1-2-sh6 |
| 9 | Gõ khắp làng, không ai thức | s1-2-sh8 |

**Tập 2: Một nút thắt lẻ**

| Trang | Việc xảy ra | Tranh lấy từ |
|---|---|---|
| 10 | Tay còn đi qua được; sợi dây thêm một nút lẻ | s1-3-sh2 |
| 11 | Ba rạng đông | s1-3-sh4 |
| 11b | Và không được nói cho nàng biết | s1-3-sh5 |
| 12 | Chị cho mượn áo, lấy đôi găng; khe cửa khép | s1-3-sh7 |
| 13 | Corin mang vòng bạc trả cho ổ bánh | s2-1-sh4 |
| 14 | Bánh chưa ai cắn; cả chợ cười | s2-1-sh5 |
| 15 | Maud gỡ biển, trả bánh, sập cửa | s2-1-sh8 |

**Tập 3: Lần mặc cả thua duy nhất**

| Trang | Việc xảy ra | Tranh lấy từ |
|---|---|---|
| 16 | Tấm biển cháy trong lò; "khuân củi đi" | s2-2-sh2 |
| 17 | Hai nốt, ba nốt; cả hai cười | s2-2-sh4 |
| 18 | Sữa đổi củi thì được; ổ bánh thì không | s2-2-sh5 |
| 19 | "Chẳng ai hỏi bao giờ" | s2-2-sh6 |
| 19b | Corin bịt miệng mình, rồi chạy | s2-2-sh7 |
| 20 | Maud đem cốc hỏi Tibb; cái nháy mắt dừng lại | s2-3-sh2 |
| 21 | "Ông cho đấy." | s2-3-sh3 |
| 22 | "Thế thì vẫn tính. Chạy đi, cháu." | s2-3-sh5 |
| 23 | "Tôi lấy một cái cúc áo!" | s2-3-sh7 |
| 24 | Hai bàn tay, khe cửa khép; "còn một đêm nữa" | s2-3-sh8 |

**Tập 4: Hòn than**

| Trang | Việc xảy ra | Tranh lấy từ |
|---|---|---|
| 25 | Lò nứt, làng đói; Maud chờ trước Tường | s3-1-sh1 |
| 26 | Chỉ còn ba chữ nữa | s3-1-sh4 |
| 26b | Chàng buông chiếc cúc | s3-1-sh5 |
| 27 | Hòn than để sưởi tay | s3-1-sh7 |
| 28 | Maud chắn cửa lò | s3-2-sh2 |
| 28b | Tibb: "Ra giá đi" | s3-2-sh3 |
| 29 | Bàn tay trần của Tibb kể chuyện đứa bé | s3-2-sh5 |
| 29b | "Nó có phiền gì đâu, mẹ cháu ấy" | s3-2-sh5 |
| 30 | Than rơi vào lò | s3-2-sh7 |
| 31 | Cả làng chạy ùa đến ăn bánh | s3-2-sh8 |
| 31b | Than về lại trong nồi: "thế thì chẳng có gì được cho" | s3-2-sh9 |

**Tập 5: Ổ bánh đổi lấy lửa, và một năm sau**

| Trang | Việc xảy ra | Tranh lấy từ |
|---|---|---|
| 32 | "Một ổ bánh đổi lấy lửa" | s3-3-sh1 |
| 32b | Corin nhìn về nhà, rồi bẻ ổ bánh | s3-3-sh3 |
| 33 | Tay dừng như chạm tuyết; "Đó là mẹ tôi" | s3-3-sh4 |
| 34 | Sunnifa khoác áo cho em | s3-3-sh6 |
| 35 | "Thế là bao nhiêu?" Chiếc cúc cứu chị | s3-3-sh7 |
| 36 | Hai nốt, ba nốt; hòn than phải có người nuôi | s3-3-sh9 |
| 37 | Một năm sau: Sunnifa mua bánh bằng chiếc cúc | new-1 |
| 38 | Một cô bé bị bỏ lại nhìn cái bánh ngọt | new-2 |
| 39 | Maud suýt nói "Không gì cả"; "Một bài hát" | new-3 |
| 40 | Bàn tay nhỏ vừa khít dấu tay cũ | new-4 |
| 41 | "Lão đói rồi" | new-5 |
| 42 | Hàng rào đứng một mình trong nắng sớm | new-6 |

## 3. Dòng chạy

| Bước | Việc | Ai làm | Ra gì | Bạn làm gì |
|---|---|---|---|---|
| 1. Cắt trang | Chọn câu giữ lại cho 50 trang, hai thứ tiếng | Claude; code kiểm từng câu có thật trong truyện | `pages.json` | – |
| 2. Nghe thử nhịp | Sinh cả 50 trang bằng Thiện Minh và Lewis, nghe trước khi vẽ | máy cloud (CPU) | 5 tệp nghe mỗi tiếng | Nghe; trang nào chán thì cắt |
| 3. Nhân vật và nét vẽ | 3 kiểu nét, rồi ảnh chuẩn 4 nhân vật và 4 nơi | Colab | bảng nhân vật | Chọn |
| 4. Vẽ trang | 3 bản mỗi trang, có ảnh chuẩn làm mẫu; tranh không có chữ | Colab | khoảng 48 khung × 3 | Duyệt bản Claude đề xuất |
| 5. Giọng thật | Sinh từng câu, 3 bản, chọn bản tốt; đo tốc độ từng câu | Colab | tiếng từng trang | Nghe lại chỗ bị đánh dấu |
| 6. Âm nền | Lửa, gió, tiếng huýt; nhạc rất nhỏ ở trang 1, 17, 31, 36 | Colab hoặc kho âm thanh có giấy phép | tiếng nền | – |
| 7. Ghép | Chữ, tranh, tiếng, chuyển trang | code | sách mở bằng trình duyệt có nút Anh/Việt; mp4 từng tập cho mỗi tiếng | Xem lần cuối |

Làm bước 2 trước bước 4: đổi lời thì rẻ, vẽ lại thì đắt.

Code tự kiểm: câu nào không có trong truyện; trang quá 30 giây; hai trang dài liền nhau; hình đứng quá 15 giây; hai thứ tiếng lệch nội dung; câu đọc nhanh hoặc chậm hơn 15% so với mức chung.

## 4. Mô hình

| Việc | Chọn | Dự phòng | Ghi chú |
|---|---|---|---|
| Giọng Việt | VieNeu-TTS v3 Turbo | VoxCPM2 | 25 giọng Bắc, Trung, Nam; kiểu đọc đi theo giọng chọn, không chỉnh bằng lệnh |
| Giọng Anh | Kokoro-82M | Chatterbox; VoxCPM2 | VieNeu cũng đọc được tiếng Anh: thử xem một người kể được cả hai thứ tiếng không |
| Tranh | FLUX.2 klein 4B | Qwen-Image-Edit-2511 | Bản dự phòng nặng hơn nhưng giỏi giữ nhân vật từ ảnh mẫu |

Thẻ mô hình trên Hugging Face ngày 2026-12-23 ghi Apache 2.0 cho tất cả, riêng Chatterbox là MIT. Vẫn phải đọc tệp LICENSE gốc trước khi bán. Nếu nhái giọng một người thì phải là giọng của bạn hoặc của người đã đồng ý.

Tên riêng (Corin, Sunnifa, Maud, Marlhope, Evenland) cần bảng cách đọc cho bản Việt, thử ở bước 2.

## 5. Bản thử trước: cảnh quầy bánh, trang 6 đến 9

Khoảng 1 phút 45 giây tiếng Anh, 1 phút 25 giây tiếng Việt (ước tính theo số từ). Có đủ thứ cần thử: đùa, ấm, gấp, hai nhân vật chính, và ba câu của cú lật cuối.

Thử 3 giọng Việt × 2 giọng Anh và 2 kiểu nét. Đạt khi:
1. Nghe hết một mạch, không muốn tua.
2. Nhận ra Corin và Maud là cùng một người ở cả bốn trang.
3. Ba câu ở trang 7 nghe vừa buồn cười vừa thật thà.

Không đạt thì đổi giọng hoặc nét, chưa đụng đến các trang còn lại.

## 6. Tranh chuyển động

Đích là sách tranh động: tranh vẽ giữ nguyên nét, chỉ vài thứ trong tranh cử động. Không làm phim hoạt hình đầy đủ: nhân vật không mấp máy môi, vì người kể nói thay mọi người.

| Mức | Cái gì động | Làm bằng | Dùng cho |
|---|---|---|---|
| 1 | Máy lia và phóng chậm, tuyết rơi, đèn lung linh, hơi thở, lớp trước lớp sau trượt lệch nhau | code (ffmpeg, canvas), CPU | mọi trang |
| 2 | Một cử động ngắn 4 đến 5 giây trong tranh, rồi đứng lại ở khung cuối | mô hình ảnh ra video trên Colab | khoảng 12 trang đinh |

Trang đinh ở mức 2: 1 (Tường mở), 2 (tay đặt vào dấu tay), 7 (đưa bánh), 8 (cửa sập), 17 (cười), 23 (Maud chạy), 30 (than rơi), 32b (bẻ bánh), 34 (khoác áo), 39 (đứa bé huýt sáo), 40 (tay chạm khoảng không), 42 (nắng lên hàng rào).

Mô hình: thử Wan2.2 TI2V-5B trước (Apache 2.0; 720p, 24 hình/giây; hợp máy L4). LTX-2.x là dự phòng (giấy phép riêng: tổ chức có doanh thu từ 10 triệu đô một năm phải mua). Chưa có nguồn nào cho biết hai mô hình này giữ nét tranh vẽ tốt đến đâu: phải thử ở bản mẫu.

Đạt khi: mặt và áo không đổi trong lúc động; bàn tay không thừa ngón; nét vẽ không hóa ảnh chụp. Trang nào không đạt sau 3 lần thì lùi về mức 1.

Người dùng chọn ngày 2026-12-23: mức 1 cho mọi trang, thêm mức 2 cho 12 trang đinh; giọng Thiện Minh cho tiếng Việt. Notebook vẽ thử: `colab/book_pilot.ipynb` (hai kiểu nét, trang 6 đến 9, trang 7 và 8 có cử động).

Thứ tự: giọng, rồi tranh tĩnh, rồi mới động. Độ dài cảnh lấy từ giọng, khung đầu lấy từ tranh đã duyệt.

### Vẽ thử lần 1 (2026-12-23): chưa đạt

- Đạt: trang 6 và 7 ở cả hai kiểu; ánh đèn, tuyết, chỗ đứng đúng; mỗi tranh khoảng 3 giây trên A100.
- Hỏng: Maud giống trẻ con, Corin mặc như học trò; trang 8 trộn hai người làm một ở cả bốn bản; trang 9 kiểu B thừa đứa bé, ổ bánh quá to; bốn đoạn cử động hết bộ nhớ.
- Nguyên nhân tay chân lộn xộn: mô hình vẽ nhỏ, chạy rút còn 4 bước; mỗi tranh đòi hai người làm hai việc cùng lúc; đưa hai ảnh người vào một lượt nên hai thân nhập một.

### Luật chống hỏng tay chân (dùng từ lần 3, `colab/book_pilot3.ipynb`)

1. Mỗi tranh một cử chỉ. Bàn tay nào không có việc thì khuất: sau lưng, dưới mặt bàn, trong găng, dưới áo choàng.
2. Vẽ nơi chốn trống trước, rồi thêm từng người một.
3. Trang vẽ bằng Qwen-Image-Edit-2511 (Apache 2.0) với bản chạy 8 bước; mô hình nhỏ chỉ vẽ ảnh chuẩn và nơi chốn.
4. Mỗi trang sáu bản; Qwen3-VL đếm người, tay, chân rồi xếp hạng; Claude xem lại bằng mắt; người dùng duyệt.
5. Bản tốt mà chỉ hỏng một bàn tay thì sửa riêng chỗ đó, không vẽ lại cả trang.
6. Chỉ cho cử động những tranh đã đạt.

Theo luật 1, trang 8 đổi thành: cửa chớp đã đóng, Corin đứng một mình, vệt đèn lọt qua khe (đúng khung hình s1-2-sh7-kf2).

### Vẽ thử lần 3 (2026-12-23): tay chân đạt, nét vẽ không đạt

- 24 tranh: máy đếm không thấy tay chân thừa hay thân nhập; Claude xem bảng tranh cũng không thấy. Cách thêm từng người một dùng được.
- Mất nét vẽ: tranh thành hoạt hình bóng, nền xanh gắt, người như dán lên nền; Maud mập và già, Corin tóc nâu và áo khoác hiện đại, Tibb mặc quần bò, mỗi trang một kiểu nét. Nguyên nhân: ảnh chuẩn và nơi chốn vẽ bằng FLUX.2-klein-base, đã sai nét từ đầu.
- Lần 4 (`colab/book_pilot4.ipynb`): lấy tranh đẹp của lần 1 (`runs/pipe-unpaid-loaf-2/book/look/`) làm gốc, chỉ sửa người; bỏ FLUX.

### Vẽ thử lần 4 (2026-12-23): đạt cách vẽ

- Giữ được nét màu vẽ tay của lần 1, người thành người lớn, máy đếm và Claude xem bảng tranh không thấy tay chân thừa trong 36 tranh. Bản chọn tạm nằm ở `runs/pipe-unpaid-loaf-2/book/look/C_*.jpg`, chờ người dùng duyệt mặt nhân vật.
- Phải sửa khi vẽ cả cuốn:
  1. Quầy bánh mỗi trang một hình. Chốt một quầy (mẫu `C_p06_3`), mọi trang có quầy đều vẽ từ nó.
  2. Trang 8: đèn phải nằm sau cửa chớp, không ở ngoài.
  3. Trang 9: cửa có khe thư là hiện đại, tường sáng quá, Corin quay lưng với cửa. Vẽ lại từ ngôi làng của `C_p06_3`.
  4. Tibb: mũ nỉ vành kiểu hiện đại và mặt cau có. Cần mũ trùm nỉ, mắt hiền tinh quái.
  5. Tóc Corin lúc ngắn lúc dài: chốt dài chấm hàm như `C_corin_1`; giày Maud bỏ dây buộc.

### Chốt nơi chốn (`colab/book_places.ipynb`)

- Người dùng đã duyệt mặt Maud (`C_maud_3`), Corin (`C_corin_1`), Sunnifa (`C_sunnifa_2`) ngày 2026-12-23.
- Lượt này vẽ bảy nơi (quầy, Tường mở, Tường khép, dấu tay, hàng rào, lò bánh, ngõ làng), Tibb, đứa bé, người Evenland, và trang 7, 8, 9 để thử nơi chốn có giữ nguyên không. Chọn xong mới vẽ cả 50 trang.

Kết quả lượt nơi chốn (2026-12-23), bản chọn là `look/D_*.jpg`:
- Đạt: quầy, lò bánh, ngõ làng, Tibb, đứa bé, người Evenland, trang 7 và 8 (quầy giữ nguyên qua ba trang).
- Hỏng: Bức Tường, dấu tay, hàng rào. Mô hình sửa ảnh bám bố cục của ảnh mẫu, nên người và quầy của trang 6 lọt vào; vẽ chồng lần hai thì màu gắt.
- Cách mới (`colab/book_wall.ipynb`): `colab/sketch_places.py` phác bố cục (`look/K_*.jpg`), mô hình chỉ tô; ảnh được làm dịu màu trước mỗi lần vẽ chồng. Thử luôn trang 1, 5, 9, 17.
- Máy đếm hay chấm Corin là trẻ con vì mặt tròn khi vẽ nhỏ: Claude tự xem, không theo máy ở điểm này.

Kết quả lượt Bức Tường (2026-12-23):
- Đạt: trang 17 (`look/D_p17.jpg`), dấu tay, vách tuyết khép, hàng rào. Khe mở được ghép bằng code vào chính vách khép, nên Tường mở và khép là một.
- Hỏng: trang 1 và 5 (vẽ chồng lần hai cháy màu, Tibb và Sunnifa đứng sai chỗ), trang 9 (cửa sáng quá). `soft()` không đủ.
- Cách dùng từ nay (`colab/collage.py`): cắt nhân vật khỏi ảnh chuẩn, đặt sẵn vào nơi chốn theo toạ độ, mô hình chỉ vẽ một lần; `grade()` kéo màu về đúng bảng màu. Xem trước bố cục được mà không cần GPU.
- `colab/book_ep12.ipynb`: cảnh Evenland và 14 trang còn lại của tập 1, 2.

Kết quả tập 1 và 2 (2026-12-23): đặt sẵn người rồi vẽ một lần là cách đúng.
- Đạt: trang 1, 3, 5, 5b, 9, 13, 14 (`look/D_p*.jpg`), cộng 6, 7, 8, 17 từ trước.
- Vẽ lại: 2, 4, 10 (dấu tay to gấp ba bàn tay Corin, trong khi truyện nói vừa khít; nay `D_face.jpg` có dấu tay đúng cỡ), 11, 11b, 12 (cảnh Evenland bị tăng tương phản nên gắt; 11b còn đổi vai hai người, nay lời vẽ gọi theo màu tóc), 15 (mặt Maud đỏ rực).
- `colab/book_ep3.ipynb`: bảy trang trên và chín trang tập 3.
- `colab/film.py`: ghép tranh, tiếng, chữ, tuyết rơi và máy lia thành mp4.

Người dùng xem tập 1 (2026-12-23) và chê ba điều:
- Corin đổi mặt, tóc dài thành tóc ngắn. Nguyên nhân: trang 6, 7, 8, 14 sửa từ tranh thử đầu tiên, trước khi khuôn mặt được duyệt; Maud ở các trang ấy cũng khác. Quy tắc từ nay: mọi trang có người đều ghép từ hình đã duyệt (`P_*`), không sửa từ tranh cũ. Sáu trang quầy bánh (6, 7, 8, 13, 14, 15) vẽ lại trong `colab/book_ep3.ipynb`; mô hình đếm tay chân nay hỏi thêm tóc Corin có ngắn không.
- Quá nhiều "said". Lời để nghe nay nằm riêng ở `heard.json`: ai nói, câu gì, nói thế nào. Chỉ cắt câu dẫn; bản truyện giữ nguyên.
- Giọng chưa phải người kể chuyện. Đang thử VoxCPM2 (Apache 2.0): nhận chỉ dẫn cách nói cho từng câu; giọng tạo từ lời mô tả, không nhái ai.

Dàn giọng (2026-12-23, người dùng yêu cầu mỗi nhân vật một giọng, sinh trên Colab):
- `colab/cast.py`: bảy giọng tạo từ lời mô tả (người dẫn chuyện, Corin, Maud, Sunnifa, Tibb, cô bé, cậu bé). `heard.json` có đủ 5 tập, 267 câu, mỗi câu ghi người nói và cách nói.
- Bản tạm chọn: tiếng Việt lấy bản 1, riêng Corin bản 2; tiếng Anh lấy bản 2, riêng Sunnifa và Tibb bản 1. Chờ người dùng nghe.
- `colab/voice_book.ipynb`: đọc cả hai thứ tiếng; Whisper nghe lại từng câu, câu nào sai chữ thì đọc lại, tối đa ba lần.

Người dùng nghe dàn giọng VoxCPM2 và loại hẳn ("tệ, không dùng được"). Đã gỡ `cast.py`, `make_voice_notebook.py` và `voice_book.ipynb` (còn trong git, commit 591fe79); `heard.json` vẫn dùng.
Tìm trên GitHub (2026-12-23):
- `debpalash/VoiceStudio`, bản thay ElevenLabs nhiều sao nhất: là vỏ bọc nhiều mô hình; mô hình mặc định OmniVoice có trọng số CC-BY-NC, không dùng để bán được.
- `fishaudio/drama-3`: làm cho cảnh nhiều vai và nội dung dài, có tiếng Việt, một văn bản tối đa 16 vai. Giấy phép cộng đồng: miễn phí cả khi bán, nếu doanh thu năm dưới 500.000 USD; phải ghi "Built with Fish Audio". Bản int4 cần 20,8 GB cho trọng số.
- Nghe thử một cảnh trước khi làm cả truyện: `colab/drama_try.ipynb`, giọng mẫu lấy từ giọng có sẵn của VieNeu. Người dùng chê cả Thiện Minh nên bản thử có bốn người kể khác: máy tự chọn, Mỹ Duyên, Đức Trí, Ngọc Huyền.

Người dùng không có A100, có L4 (24 GB), ngày 2026-12-23:
- Giọng: `colab/drama_try.ipynb` chạy Drama 3 bản GGUF Q3 (18,9 GiB, `Jmica/Drama-3-GGUF`) bằng audio.cpp, biên dịch từ mã nguồn, 4 lớp chuyên gia đặt ở CPU cho đỡ chật.
- Tranh: `colab/book_l4.ipynb` nén mô hình vẽ còn 4 bit; mỗi lượt chỉ vẽ 12 trang, 3 bản mỗi trang. Lượt này: phần còn thiếu của tập 1 và 2. Tập 3 để lượt sau (đổi `NOW`).

Chuyển sang Kaggle (hai T4, miễn phí), 2026-12-23: `colab/kaggle.py` gửi bài và lấy kết quả, `colab/kaggle_job.py` chạy bên đó.
- Tranh: 4 bit trên một T4 ra lấm tấm và méo mặt, bỏ. 8 bit chia hai card giữ đúng nhân vật; 4 bước tốt ngang 8 bước, khoảng 5 phút một tranh.
- Vì vậy Colab miễn phí (một T4) không vẽ được, notebook `book_l4.ipynb` (4 bit) cũng không nên dùng.

Người dùng chê tranh trang 6 và 8 (2026-12-24): tỷ lệ người sai, vẽ cho có. Đúng: người dán to gần gấp đôi so với nhà và quầy, và trang nào cũng đứng một kiểu. Các trang trong `PAGES` đều mắc lỗi này, không vẽ tiếp theo bố cục đó. Đang thử `TRIAL` (đúng tỷ lệ, máy quay gần hơn, có cử chỉ): cách a giữ bản ghép, cách b để mô hình tự dựng từ nơi chốn và hai hình nhân vật.

Giọng Drama 3 trên một T4 (2026-12-24): chạy được trên Colab miễn phí. Phải đặt `moe_cpu_expert_layers=24` (16 và 20 hết bộ nhớ thẻ) và `fish_drama3.codec_window_frames=64` (không có thì bước đổi ra âm thanh đòi 4 đến 6 GB một lần). Dựng audio.cpp trên 2 nhân mất khoảng 80 phút; hai lượt dựng không được chạy chồng nhau. Mỗi nửa cảnh (khoảng 40 giây lời) mất 4 đến 5 phút máy. Trên Kaggle bài giọng bị hủy bốn lần ở phút 23 đến 33, chưa rõ vì sao; bài chỉ vẽ tranh thì không bị.
Người dùng nghe bản giọng máy tự chọn: "gần đạt", muốn nhanh hơn và ấm hơn một chút. Sau đó nghe ba người kể theo mẫu VieNeu (nữ Nam, nam Nam, nữ Bắc) và bốn nhân vật theo mẫu VieNeu (Corin, Maud, Sunnifa, Tibb): không chọn ai, đòi đổi cả bốn. Kết luận: không lấy giọng có sẵn của VieNeu làm mẫu nữa; thử để Drama 3 tự tạo giọng (nhiều hạt giống), bản nào được chọn thì dùng chính nó làm mẫu cho cả truyện.

Bài book-2 (2026-12-24, 12 trang x 3 bản, cách tự dựng cảnh, 4 tiếng 13 phút trên Kaggle): tôi chấm đạt 6 trang (p07 bản 1, p08 bản 3, p11 bản 3, p11b bản 2, p13 bản 3, p14 bản 3), tạm được 3 trang (p02 bản 2: tay đặt cạnh chứ không trong dấu tay; p06 bản 2: Corin còn đứng đơ; p15 bản 1: Maud chưa giận), hỏng 3 trang (p04: thừa một bàn tay lạ; p10: Corin đứng trong khe tối thay vì thò tay vào khe; p12: hai Sunnifa hoặc ba người). Lỗi lặp lại: nhân bản nhân vật ở trang chỉ có một người hoặc khi hai người cùng mặc áo choàng xám; vòng lá bạc ra thành dải ruy băng hoặc lá xanh.

Bài book-3 (vẽ lại sáu trang, lời tả chặt hơn): chỉ p15 bản 6 đạt, p12 bản 6 tạm được (thiếu áo choàng trên vai Corin); p02, p04, p10 vẫn mọc tay lạ, p06 vẫn đưa Corin vào trong quầy. Vẽ lại từ đầu lặp đúng lỗi cũ. Đổi cách (`EDIT` trong `make_book_notebook.py`): lấy bản gần đúng nhất làm ảnh gốc (`look/E_*.jpg`) và chỉ sửa một chỗ sai; trang 6 sửa từ trang 7 đã đạt.

Bài book-4 (sửa một chỗ trên bản gần đúng): p04 và p12 đạt cả ba bản, p10 hết bàn tay lạ (nhưng Corin chạm tường chứ không thò tay vào khe: tạm được). p02 xoá luôn dấu tay hoặc để tay cạnh dấu tay; p06 hỏng nặng vì lệnh sửa đổi quá nhiều thứ một lúc (đổi vai, thêm người). Bài học: mỗi lần sửa chỉ một thứ, càng nhỏ càng chắc. `p02f`, `p06f` là lượt sửa nhỏ hơn.

Bài book-5 (sửa rất nhỏ): p06f bản 1 đạt (trang 7 với Maud cười to), p02f bản 1 tạm đạt (tay đè một phần lên dấu tay, mất đôi găng và dấu tay nhỏ). Tổng 12 trang: 10 đạt, p02 và p10 tạm.

Giọng trên Kaggle đã chạy được (bài corin-1, 2026-12-24): chế độ `own` của `kaggle_job.py` dùng chương trình dựng sẵn đặt trong một bộ dữ liệu riêng tư của Kaggle (`cineweave-drama-cli`, tệp `cli.tgz`), không dựng lại nên không còn bị hủy giữa chừng. Cả bài mất 12,5 phút: tải mô hình 2 phút, mỗi giọng 15 giây lời mất 40-75 giây (nhanh hơn Colab vài lần). 12 hạt giống cho Corin ra 7 giọng nam (f0 trung vị 108-139 Hz: 202, 303, 707, 808, 909, 1010, 1111) và 5 giọng nữ hoặc lưng chừng. Lời đúng hoàn toàn theo Whisper: 202, 808, 909; ba bản này được gửi cho người dùng chọn.

Dàn giọng đã chọn (2026-12-24): người dùng nghe các giọng Drama 3 tự tạo, thấy "có vẻ ổn" và giao việc chọn theo tính cách nhân vật. Chọn bằng số đo (cao độ trung vị, độ lên xuống, độ sáng), ghi ở `runs/pipe-unpaid-loaf-2/book/voice/cast.json` kèm lý do từng vai: người kể nam trầm 121 Hz, Corin 139 Hz, Maud 180 Hz, Sunnifa 162 Hz (tối hơn Maud), ông lão Tibb 86 Hz, cô bé 260 Hz, cậu bé 285 Hz. Các tệp `voice/<vai>.ogg` là giọng mẫu để mô hình giữ đúng giọng. Chế độ `lines` của `kaggle_job.py` đọc từng câu của `heard.json` theo vai: mỗi vai đọc hết câu của mình trong một lượt (nạp mô hình một lần), nếu lượt gộp hỏng thì đọc từng câu; chỉ dẫn đọc lấy từ ý đầu của `how`, bỏ các ý làm chậm ("slow"...) và đổi "hushed" thành "quiet" vì người dùng muốn người kể nhanh hơn một chút.

Khổ 9:16 (người dùng yêu cầu 2026-12-24): phim ra khổ dọc 1080×1920. Bản thử thứ nhất: trang sách dọc, tranh trong khung 4:3 ở nửa trên (máy quay lia trong tranh ngang 16:9), câu đang đọc ở nửa dưới trên nền giấy, có tên người nói. Cách thứ hai chưa thử: nhờ mô hình vẽ nối trời và đất để tranh phủ kín khung dọc (thêm khoảng 6 phút máy cho mỗi tranh).

Lời đọc tập 1 và 2 (bài read-1, 2026-12-24): 92 câu trong 34 phút trên Kaggle, lượt gộp `--batch-text-file` chạy được (tệp ra `line_<n>.wav` theo thứ tự dòng), mỗi câu khoảng 20 giây máy. Soát bằng Whisper: bản nhỏ nghe sai dấu và tên riêng rất nhiều (46 câu "lệch"), bản large-v3-turbo có gợi ý tên riêng thì chỉ còn 12 câu lệch một hai chữ, phần lớn là dấu và âm cuối (n/ng, hỏi/ngã). Không câu nào đọc cả chỉ dẫn trong ngoặc vuông; chỉ dẫn `[laughing]` cho ra tiếng cười thật. Câu "Thế là sòng phẳng" của Sunnifa với chỉ dẫn `[solemn]` bị đọc thì thầm (không đo được cao độ): đọc lại không chỉ dẫn. Bài read-2 đọc lại 9 câu, mỗi câu hai bản.

`colab/film.py` đã viết lại cho khổ dọc 1080×1920 và lời theo vai: tranh trong khung 1000×750 ở trên (máy quay, tuyết, lửa đèn như cũ), câu đang đọc ở dưới trên nền giấy kèm tên người nói; câu dài cắt ở dấu chấm hoặc dấu phẩy, không đổi chữ nào; tiếng nhanh hơn 1,07 lần và ấm hơn theo ý người dùng. Tranh cuối của 12 trang đã duyệt lưu ở `look/F_p*.jpg`. Dựng tập 1 (4 phút 21 giây) mất 3,6 phút trên 4 nhân.

Bài read-2 (đọc lại 9 câu, hai bản mỗi câu, 13 phút): lấy bản mới cho p01_00 (s8), p04_00 (s9), p04_05 (s8), p05_02 (s9), p13_04 (s8), p14_05 (s8) và hai câu "Thế là sòng phẳng" của Sunnifa (s9: có tiếng, 149 Hz; bản s8 trầm xuống 109 Hz, xa giọng mẫu); giữ bản cũ cho p04_03. Người kể đọc "quang đãng", "chị", "nhún", "tít" giống nhau ở cả ba hạt giống ("quan đảng", "chỉ", "nhúng", "tích" theo Whisper): đó là chất giọng của giọng mẫu hoặc tật của máy nhận dạng, đọc lại không đổi được; cần người nghe. Tập 1 (4 phút 21 giây) và tập 2 (3 phút 45 giây) đã dựng khổ dọc; lời tập 3 đến 5 (175 câu) đang đọc ở bài read-3.

Lời tập 3 đến 5 (bài read-3, 66 phút): 172 trên 175 câu ra đủ rồi bài dừng ở câu hai người cùng nói ("corin+sunnifa", trang 37) vì mã chưa biết vai ghép; đã sửa: câu ghép được mỗi người đọc một bản (tệp có đuôi .corin, .sunnifa) và film.py chồng hai tiếng lên nhau. Ba câu thiếu đọc bù ở read-4 (cô bé 237 và 221 Hz, đúng giọng trẻ; câu của Sunnifa hai bản mới đều trầm 109 đến 127 Hz nên dùng lại bản 149 Hz của chính câu ấy ở trang 5b). Soát bằng Whisper lớn: các lệch lặp lại nhiều nhất là than/thang (9 lần), huýt/huyết (5), cúc/cút (5), Tibb/thiếp, trút/trúc, sắt/sắc: cùng một kiểu n-ng, t-c, tức chất giọng của người kể hoặc tật của máy nghe, không phải sai chữ. 15 câu đọc lại ở read-5 (hai hạt giống): hai câu của Maud thì thầm hoặc trầm như giọng nam vì lời dặn "mock solemn", cậu bé ra 97 Hz (giọng người lớn), Corin "Thế là bao nhiêu?" lên 257 Hz, một câu của Maud sai hẳn chữ, và vài câu sai một chữ thật.

Tranh tập 3 (10 trang, bài book-6) và tập 4 (11 trang, bài book-7) soạn theo cách đã duyệt: ảnh nơi chốn + bảng nhân vật, ba bản mỗi trang. Chỗ đã lược cho mô hình vẽ nổi: mỗi tranh nhiều nhất hai người ở gần (trang 28b chỉ Tibb và Corin, trang 30 không có cô bé), trang 31 là cảnh ngoài phố với ô cửa đỏ và dân làng nhỏ ở xa, hai trang 29 và 29b là cảnh nhớ lại, vẽ màu nhạt. Trang có than đỏ thì bỏ câu cấm "no magic glow".

Bài read-5 (15 câu, hai bản mỗi câu, 25 phút): lấy bản mới cho 12 câu (p18_01 s9, p18_03 s8, p19_05 s9, p19b_02 s9, p21_00 s8, p21_03 s9, p25_01 s9, p26_00 s9, p27_02 s9, p28_02 s8, p28b_06 s9, p35_01 s8); giữ bản cũ cho p27_03 ("sưởi" nghe thành "sửa" ở cả ba hạt giống), p31b_00 ("cời" thành "cười" ở cả ba) và câu của cậu bé p31_04. Bài học về đo cao độ: với câu ngắn và giọng trẻ, trung vị của pyin hay rơi xuống bậc dưới (cậu bé đo ra 97 Hz ở cả ba bản, nhưng yin cho 254 đến 321 Hz và khoảng cách các bội âm là 250 đến 281 Hz, đúng với giọng mẫu 285 Hz); vì thế trước khi kết luận "sai giọng" phải đo thêm bằng yin và khoảng cách bội âm. Lời tiếng Việt cả năm tập đã đủ 267 câu trong một thư mục (ngoài repo, vì nặng). Bài book-7 (tranh tập 4) đã gửi.

Tranh tập 3 (bài book-6, 30 bản): bốn trang đạt ngay (17 dùng lại tranh cũ D_p17 vì ba bản mới đều thừa người hoặc thiếu củi; 21 bản 2; 22 bản 3; 24 bản 2). Sáu trang sửa một lỗi ở bài book-9: 16 (Corin cầm khay thay vì ổ bánh), 18 (khay bột thay vì một ổ bánh trên bàn; gùi còn trên lưng), 19 (gùi còn trên lưng dù lời kể nói đã đặt cạnh cửa), 19b (tay chưa che miệng), 20 (ông Tibb đưa cốc lên miệng như uống, tay còn găng), 23 (Corin đứng ngoài khe thay vì trong khe). Nhận xét: trong lò bánh mô hình giữ nguyên góc rộng của ảnh nơi chốn nên người nhỏ (cao chừng 200 điểm ảnh) và hay thừa người (4 trên 15 bản); ở bờ rào và Bức Tường thì tỷ lệ đúng và không thừa ai. Ông Tibb trong bảng nhân vật đội mũ phớt nâu, còn tranh tập 1 đội mũ trùm; lời tả đã đổi thành mũ phớt cho khớp bảng nhân vật (tập 1 là năm thứ nhất, tập 3 là năm thứ hai). Đường máy quay tập 3 đã có trong film.py.

Khổ dọc 9:16: người dùng chọn giữ kiểu trang sách (tranh trong khung trên nền giấy, chữ ở dưới) cho cả năm tập và bản tiếng Anh; không làm bản tranh phủ kín khung.

Tập 3 đã dựng và gửi (4 phút 42 giây, 10 trang). Bài book-9 (sửa tập 3, 16 bản): lấy p16g bản 2 (Corin ôm ổ bánh, Maud quay về phía lò), p18g bản 2 (một ổ bánh trên bàn, gùi cạnh cửa; bản 1 đổi tóc Corin sang nâu nên bỏ), p19e bản 1, p19be bản 2 (Corin che miệng; Maud cũng đưa tay lên miệng), p20e bản 1 (ông Tibb cầm cốc ngang ngực, không uống; tay vẫn còn găng, sửa tiếp ở p20f), p23e bản 1 (Corin đứng trong khe). Sửa gộp hai lỗi một lần có khi được (16, 18 bản 2) có khi hỏng (18 bản 1): vẫn nên chạy cả bản sửa đơn lẫn bản gộp.

Tranh tập 4 (bài book-7, 33 bản): đạt ngay trang 25 (bản 2), 26b (bản 3), 28 (bản 3), 29b (bản 2), 31 (bản 1). Sửa một lỗi: 26 (Corin chưa cầm cúc áo), 27 (trong nồi là ngọn lửa chứ không phải một hòn than), 28b (ông Tibb và Corin đứng nhìn ra, chưa nói với nhau), 29 (mô hình tự thêm một người đàn ông mặc đồ hiện đại: vì lời tả có câu so chiều cao "người lớn"; sửa thành Tibb trẻ áo choàng xám, có bản dự phòng bỏ hẳn người đó). Vẽ lại ở góc gần lò (ảnh nơi chốn mới D_oven cắt từ D_bake): 30 (cả ba bản hai người đứng không, không ai đổ than) và 31b (Maud thấp quá so với Corin, lò còn củi). Bài book-10 (sửa tập 4 và p20f) CHƯA gửi được: Kaggle chỉ cho hai bài GPU cùng lúc, một chỗ là book-8 (tập 5), chỗ kia là bài riêng của người dùng. Đường máy quay tập 4 đã có trong film.py, trừ trang 30 và 31b.

## Dịch lại lời đọc tiếng Việt và thêm lời dẫn (2026-12-25)

Người dùng xem ba tập đầu và báo: "mạch truyện dịch ra tiếng Việt khó hiểu quá", không nắm được mạch. Soát lại thấy ba nguyên nhân: (1) khi cắt truyện thành trang, các câu giới thiệu bị bỏ (Corin là người xứ bên kia Bức Tường, sợi dây đầy nút của Sunnifa, ông Tibb là ai, vì sao Corin đói, ổ bánh vừa ra lò, Maud và Corin đang ở đâu khi sang cảnh mới); (2) luật của xứ ấy chỉ được gợi ý, đến tập 4 ông Tibb mới nói thẳng; (3) bản dịch bám từng chữ ("khe cửa", "người ấy", "không ra giá", "với người ấy khe cửa chỉ còn là tuyết"). Người dùng chọn: **dịch lại + lời dẫn**.

Đã làm trong `book/heard.json` (290 dòng, trước là 267):
- **Dịch lại 215 dòng** cho tai nghe: câu ngắn, mỗi thứ một tên, nói rõ chủ ngữ. Từ dùng thống nhất: *khe hở* (gap), *xứ Sòng Phẳng* (Evenland), *người áo xám*, *sợi dây* và *nút*, *cửa quầy* (shutter), *cho không / không đòi đổi lại* (named no price), *ra giá*, *vách tuyết* ("the gap is snow to him"), *khoanh pho mát* (tránh lẫn với bánh), *lễ Yule*. Tránh mấy chữ máy đọc hay trượt: "cời" thành "gạt", "sưởi" thành "hơ", "quang đãng" thành "trong". 52 dòng giữ nguyên chữ (dùng lại giọng đã thu), câu chốt cuối truyện giữ nguyên bản đã duyệt.
- **Đưa lại 15 chỗ của truyện gốc** (tiếng Anh nguyên văn từ `tale.md`): Corin là chàng trai Evenland, đoàn người áo xám, bím tóc và sợi dây của Sunnifa, ông Tibb thợ pho mát và hàng pho mát, Sunnifa im lặng còn nến không chảy, "năm nào ông ấy cũng trả gấp ba", Maud tay dính bột, gùi trống và quên bữa tối, ổ bánh vừa ra lò, ổ bánh vẫn ấm sau một năm, nhà lò bánh lúc nửa đêm, Corin đoán mẹ nàng nghe điệu huýt sáo, cái cốc trắng vòng xanh, chợ không họp và Maud đứng đợi trước Tường, người áo xám quay vào, lũ trẻ đói trong nhà lò bánh, cả làng kéo đến, sáng Yule trước khe hở, quầy bánh một năm sau.
- **Lời dẫn (8 dòng, đánh dấu `"src": "frame"`)**: bốn câu đầu tập 1 trên trang mới `p00` (tranh `D_wall`) nói thẳng luật của xứ Sòng Phẳng; mỗi tập sau một câu nhắc chuyện cũ ở đầu trang đầu. Đây là chữ của trợ lý điều phối, KHÔNG phải văn của truyện, không đưa vào `tale.md` và không bao giờ làm dữ liệu huấn luyện; người dùng duyệt trước khi cho đọc giọng. Lời dẫn không lộ nút thắt nào (không nói Tibb là ai, đứa bé là ai).
- `film.py`: tập 1 bắt đầu từ `p00`; chỗ nghỉ sau "Không gì cả" dời theo số dòng mới.

Hệ quả: lời tiếng Việt dài thêm khoảng 22% (mỗi tập thêm chừng một phút); ba tập đã gửi phải đọc lại và dựng lại; 238 dòng cần đọc lại (khoảng 85 phút GPU), 53 tệp giọng cũ dùng lại. `tale.vi.md` (bản truyện đầy đủ) chưa sửa theo: làm sau khi người dùng duyệt giọng văn mới. `pages.json` và `cut.txt` giữ bản cắt cũ; từ nay `heard.json` là bản gốc của lời đọc.

Bài read-6 (đọc lại 238 dòng theo lời mới, seed 7) gửi 04:42Z, xong sau 94 phút, đủ 238 dòng. Tải về bị Kaggle chặn: các lệnh liệt kê và tải tệp kết quả (ListKernelSessionOutput, DownloadKernelOutput) trả 429 liên tục hơn 20 phút dù chờ đúng Retry-After (25 đến 40 giây); nhật ký chỉ giữ phần đuôi (khoảng 220 KB, 4 tệp) nên không lấy được qua nhật ký. Cách xử lý: nghỉ hẳn mọi lệnh Kaggle 25 phút rồi tải một lượt bằng `kpull` (liệt kê theo trang, bỏ qua tệp đã có). Bài học: sau khi bài xong chỉ gọi tải MỘT lần; mỗi lần thử lại sớm có vẻ làm khóa kéo dài.

Dựng thử tập 1 với lời mới (tiếng giả cho câu chưa có giọng): chạy được, trang lời dẫn `p00` hiển thị đúng, tập 1 dài khoảng 5 phút 45 giây. Soát tranh theo lời mới thấy hai chỗ lệch: trang 5 không có hàng pho mát của ông Tibb (lời đã đưa lại câu "một hàng pho mát xếp trên tuyết"), trang 6 Corin đã cầm ổ bánh trong khi đến trang 7 Maud mới trao. Đã thêm ba khóa sửa `p05e`, `p06e`, `p06g` (nền `E_p05`, `E_p06`), sẽ chạy chung với bài sửa tập 4.

Cập nhật 08:10Z: nghỉ 25 phút rồi gọi lại vẫn 429 (sáu lần, cách nhau 7 phút). Đọc toàn bộ câu từ chối: `RESOURCE_EXHAUSTED`, không có tiêu đề hạn mức nào ngoài `Retry-After`; gọi lại đúng lúc `Retry-After` hết (bảy lần liền) vẫn bị từ chối, và `Retry-After` tăng từ 25-40 giây lên 60-95 giây. Kết luận: khóa này không phải cửa sổ ngắn; lần từ chối đầu tiên (06:26Z) đến sau hơn bốn giờ không gọi lệnh liệt kê nào, nên nhiều khả năng là hạn mức dài (theo ngày) của riêng lệnh liệt kê kết quả, hoặc tài khoản còn nơi khác đang gọi lệnh ấy. Các lệnh `state`, `log`, `push` vẫn chạy. Quy tắc từ nay: mỗi bài chỉ gọi lệnh liệt kê MỘT lần khi đã xong; bị 429 thì dừng hẳn, hẹn lại sau nhiều giờ, không thử theo `Retry-After`.

Bài book-10 gửi 08:10Z ở commit aaa2fad0aa6b: 9 khóa sửa (p20f, p26e, p27e, p28be, p29e, p29g, p05e, p06e, p06g) mỗi khóa hai hạt giống, cộng vẽ lại p30 và p31b ba hạt giống; dự kiến khoảng 2 giờ 20 phút. Một lượt kiểm tra duy nhất hẹn 10:47Z, tải luôn read-6 và book-8 nếu Kaggle đã mở.

Cập nhật 09:15Z, lấy được kết quả read-6 và book-8 bằng đường khác, do người dùng cho phép riêng một lần: một bài CPU nhỏ (`carry-1`, không tốn GPU, chạy 3 phút) nhận kết quả của hai bài kia làm đầu vào (`kernel_data_sources`, nằm ở `/kaggle/input/notebooks/<chủ>/<tên bài>/`), chép các tệp .ogg và .png rồi gọi `kagglehub.dataset_upload` (trong notebook Kaggle, kagglehub tự đăng nhập bằng danh tính của chủ notebook) để tạo kho dữ liệu riêng tư `cineweave-carry` (274 tệp, 56,8 MB; kagglehub tự gói zip khi quá 50 tệp). Từ máy này tải kho về bằng `DatasetApiService/DownloadDataset` (chạy được; `GetDatasetStatus` thì cũng bị 429). Hai tệp lệnh `kcarry.py`, `kdata.py` hiện nằm ngoài repo. Đường này chỉ dùng khi người dùng đồng ý; chưa đưa vào quy trình chuẩn.

Giọng đọc lời mới: đủ 290 dòng (238 đọc lại + 52 dùng lại). Soát bằng Whisper small rồi large-v3-turbo cho các dòng dưới 0,9: tập 1, 2, 3 không có dòng nào đọc sai cấu trúc; mọi khác biệt là một từ nghe nhầm dấu hoặc âm cuối (xứ/sứ, chác/chát, thắp/thấp, vịn/vịnh, rạng/dạng, quầy/quay, cúc/cút, huýt/huyết, Tibb/thiếp, Yule/du). Đã dựng và gửi ba tập bản lời mới: tập 1 dài 6 phút 21 giây, tập 2 dài 4 phút 20 giây, tập 3 dài 5 phút 40 giây. Tập 4, 5 đang soát chữ.

Tranh tập 5 (book-8, 12 trang x 3 hạt giống), soát bằng mắt: đạt p32 #1, p33 #2, p36 #2, p38 #1, p39 #1, p41 #2, p42 #2 (đã lưu `F_pXX.jpg` và viết SHOTS). Chưa đạt: p32b (cả ba bản Maud nhỏ như trẻ con, cảnh quá xa), p34 (Sunnifa vẫn còn áo choàng trong khi đã choàng cho Corin), p35 (áo choàng vẫn ở trên người Sunnifa, cả ba bản), p37 (Sunnifa không cầm ổ bánh; bản #1 thừa một Corin), p40 (còn dấu tay nhỏ thứ hai và vết lốm đốm trên áo). Bài book-11: sửa `p34e`, `p37e`, `p40e` (nền `E_p34`, `E_p37`, `E_p40`), và dựng hai trang từ trang đã đạt: `p32k` từ `E_p32` (giữ người và cảnh, đổi việc làm), `p35k` từ `E_p34`.

Soát chữ tập 4 và 5 (54 dòng dưới 0,9 ở Whisper small, nghe lại bằng large-v3-turbo): không dòng nào đọc sai cấu trúc; khác biệt đều là một từ nghe nhầm (than/thang, sắt/sắc, xách/sách, tro/trò, xám/sám, cúc/cút, choàng/tràng). Dòng ngắn p27 câu 2 của Maud ("Để trả ổ bánh à?", 1,5 giây) bị nghe thành "chào ô" khi gợi ý tên riêng, nhưng nghe đúng khi gợi ý từ vựng của câu, nên coi là đạt. Kết luận: cả 238 dòng đọc lại (seed 7) dùng được, không cần bài đọc lại read-7. Bài book-11 (sửa tranh tập 5) gửi 09:12Z ở commit a8729d3f948f, chạy song song với book-10.

Kho riêng tư thành cách chuẩn (người dùng đồng ý 2026-12-25, "Dùng kho Kaggle"): từ commit này, mỗi bài gửi bằng `kaggle.py push` sau khi chạy xong tự chép `/kaggle/working/out` vào `/tmp/up/<tên bài>/` rồi `kagglehub.dataset_upload` thành một phiên bản mới của kho riêng tư `cineweave-carry` (hằng `STORE` trong `colab/kaggle.py`), và in `STORED <tên bài> … version N`. Tải về bằng `kaggle.py fetch <tên bài> <thư mục> [phiên bản]` (một lệnh `DownloadDataset`, lấy đúng thư mục của bài trong tệp zip và in các thư mục có trong phiên bản đó). Mỗi phiên bản chỉ chứa bài vừa lưu; hai bài xong gần nhau thì bài trước nằm ở phiên bản liền trước, tải bằng số phiên bản. Bài gửi trước thay đổi này (book-10, book-11) không tự lưu: dùng `kaggle.py carry <tên bài chép> <bài> [<bài> …]` (notebook CPU, không tốn GPU, so khớp đúng tên thư mục để không nhầm book-1 với book-10). Lệnh `pull` cũ vẫn còn, dùng khi Kaggle không khóa lệnh liệt kê. Đã thử `fetch book-8`: 36 tệp, trùng từng byte với bản tải trước.

Tốc độ đọc (2026-12-25): người dùng nghe ba tập bản lời mới, thấy ổn nhưng giọng "chậm quá". `TEMPO["vi"]` 1,07 (khoảng 187 tiếng một phút khi đang đọc) lên 1,22 (213): vẫn bị chê chậm ("nhanh hơn nữa"). Đã gửi hai mẫu 30 giây cùng trang 2: A = 1,36 (khoảng 238 tiếng một phút), B = 1,5 (khoảng 262); chờ người dùng chọn, mã đang để 1,36. Quãng nghỉ rút ngắn: cuối trang 1,1 xuống 0,95 giây, đổi người nói 0,5 xuống 0,42, cùng người nói 0,36 xuống 0,3. Bài học: khi chỉnh theo cảm nhận (tốc độ, độ ấm) thì gửi hai mẫu ngắn để chọn, đừng đoán rồi dựng cả tập.

Người dùng chọn mẫu A: `TEMPO["vi"] = 1,36` cho cả năm tập ("apply cho các tập còn lại"). Tập 1 dài khoảng 5 phút 2 giây ở tốc độ này.

Soát tranh book-10 (24 bản) và book-11 (12 bản), lấy về qua bài chép `carry-2` (52 tệp, nhật ký in "the dataset stood at version 1 just after": con số đọc ngay sau khi tải lên nên chưa chắc là số mới, không dùng nó để suy ra phiên bản; `fetch` không kèm số phiên bản đã trả đúng hai thư mục book-10 và book-11). Đạt và đã lưu `F_pXX.jpg`: p05 (p05e #1: hàng năm bánh pho mát, vẫn còn nến; #2 mất nến), p06 (p06g #2: ổ bánh trên quầy, tay Corin trống, cẳng tay Maud dính bột; p06g #1 thừa một ổ bánh lơ lửng), p20 (p20f #1: tay cầm cốc để trần), p26 (p26e #2: tay phải ở cúc áo trên cùng, nồi còn ánh đỏ), p27 (p27e #1: một hòn than đỏ, hết lửa), p29 (p29e #1: Tibb thời trẻ áo choàng xám nhìn xuống cô bé), p34 (p34e #1), p35 (p35k #3; #2 Sunnifa xõa tóc nên bỏ), p37 (p37e #1: hai người cùng giữ ổ bánh; #2 Sunnifa vẫn quay đi), p40 (p40e #1: chỉ còn dấu tay lớn; #2 còn dấu tay nhỏ). Chưa đạt, đang dùng bản tạm trong phim: p28b (cả hai bản sửa đổi mặt ông Tibb: một bản thành người trẻ, một bản mọc râu quai nón; tạm dùng tranh nền E_p28b, hai người đứng nhìn ra), p30 (ba bản vẽ lại: #1 thừa một người đàn ông và lò đốt củi, #2 không ai làm gì, #3 Corin đặt nồi ở miệng lò nhưng cả hai nhìn ra người xem; tạm dùng #3), p31b (#1 hòn than ở mép lò, hai người nhìn ra; #3 Corin cầm nồi than nhưng cái gùi nằm trên lưng Maud; tạm dùng #1), p32b (p32k #1 dáng tự nhiên nhưng có ba nửa ổ bánh; #2 bốn mẩu; #3 áo Corin thành nâu; tạm dùng #1). Bài học: vẽ lại từ đầu ở góc lò lần thứ hai vẫn ra hai người đứng tạo dáng; từ nay cảnh có hành động thì lấy bản gần nhất làm nền rồi sửa bằng EDIT (cách này đạt 10/13 khóa lần này), không vẽ lại. Bài book-12: p30k, p30m, p31k, p31m, p28bf (chỉ quay đầu), p32m (bỏ nửa ổ bánh thừa), mỗi khóa hai hạt giống. Đường máy quay đã viết cho p30, p31b, p32b, p34, p35, p37, p40; trang 5 đổi sang `F_p05`.

Tập 4 (4 phút 59 giây) và tập 5 (6 phút 23 giây) đã dựng ở tốc độ 1,36 và gửi người dùng (2026-12-25), kèm lời nói rõ các trang còn tranh tạm (28b, 30, 31b, 32b). Soát bảng khung hình: máy quay vào đúng nhân vật; ba khung cắt mất đầu Corin đã chỉnh (p26b cảnh hai, p32 cảnh một, p36 cảnh hai). Tập 1 và tập 3 dựng lại vì tranh trang 5, 6 và 20 đã thay. Bài book-12 gửi 10:57Z ở commit 253a3bc4785a, một lượt kiểm tra hẹn 12:06Z.

Bài book-12 (12 bản sửa, 56 phút) xong; bước tự lưu vào kho lần đầu chạy thật và in `STORED book-12`, `fetch book-12` trả đủ 18 tệp. Soát bằng mắt: đạt p30 (p30k #1: Corin đứng bên trái miệng lò nghiêng nồi, Maud đứng bên phải nhìn hòn than, không ai nhìn ra; mô hình vẽ thêm một giọt than đang rơi ngoài hòn than đã nằm trong lò, đã xóa giọt đó bằng chỉnh ảnh tại chỗ trên nền đen của miệng lò để chỉ còn một hòn than; p30k #2 mất gùi và Maud nhìn ra; p30m #2 tóc Corin thành ngắn), p31b (p31k #2: Corin mở nắp nồi có một hòn than, Maud cầm cào; Corin không đeo gùi ở bản này; p31m #1 cả hai nhắm mắt; p31k #1 than thành một đống và cào giống cái chĩa), p32b (p32m #1: bàn tay chìa ra của Corin để trống, đúng hai nửa ổ bánh). Chưa đạt: p28b (p28bf #1 ông Tibb mất ria, #2 mọc râu quai nón: cứ quay đầu ông là mô hình đổi mặt), nên giữ tranh nền E_p28b (hai người đứng cạnh nhau nhìn ra, mặt ông Tibb đúng). Bài học: khóa sửa dùng KEEP ("Keep the place… Change only this") đổi được cả tư thế lẫn chỗ đứng (p30k), còn MEND chỉ quay đầu thì dễ làm lệch mặt người già có ria. Đường máy quay p30 và p31b viết lại theo bố cục mới. Không gửi thêm bài sửa nào khi chưa hỏi người dùng.

Trang 28b, lần sửa thứ ba (người dùng chọn "Sửa thêm một lần", 2026-12-25). Bài book-13, ba khóa, mỗi khóa hai hạt giống: `p28bg` chỉ cho Corin quay đầu nhìn ông Tibb, không đụng tới ông; `p28bh` và `p28bk` đưa thêm ảnh mẫu `C_tibb_2` làm ảnh 2 để giữ mặt ông (ria trắng, cằm nhẵn, mũ nâu), một bản chỉ quay đầu, một bản hai người quay hẳn vào nhau và ông giơ bàn tay trần. Sau bài này không gửi thêm bài nào cho trang 28b nếu người dùng không yêu cầu.

Bài book-13 (6 bản, 45 phút; bản có hai ảnh tham chiếu mất 424 giây mỗi bức so với 280 giây khi chỉ có một ảnh, nên ước lượng thời gian phải tính theo số ảnh tham chiếu). Lệnh `log` treo khi bài còn RUNNING: chỉ đọc nhật ký sau khi `state` báo COMPLETE. Soát trang 28b: đạt `p28bh` #2 (cận cảnh hai người quay mặt vào nhau trong bếp lò; ông Tibb đúng ria trắng, cằm nhẵn, mũ nâu, áo lông; Corin tóc ngang cổ áo, có quai gùi; nồi than đỏ trên bàn) và `p28bg` #1 (chỉ Corin quay sang, ông Tibb giữ nguyên; đạt nhưng kém hơn). Hỏng: `p28bg` #2 (ông mọc râu dù lời dặn không đụng tới ông), `p28bh` #1 (Corin vẫn nhìn ra), `p28bk` #1 và #2 (mất hẳn bối cảnh, nền trắng: lời dặn KEEP kèm ảnh nhân vật làm mô hình vẽ theo nền của ảnh mẫu). Đã lưu `p28bh` #2 làm `F_p28b.jpg` và viết lại ba cảnh máy quay. Bài học: muốn giữ mặt một nhân vật khi đổi tư thế thì đưa ảnh mẫu của người đó làm ảnh 2 và dùng lời dặn MEND (giữ nguyên bức tranh), không dùng KEEP.

Soát lại tập 4 theo từng dòng chữ (người dùng báo tập này nhiều lỗi). Lỗi chính: máy quay chia đều theo trang nên hình không khớp câu đang đọc. `film.py` nay cho mỗi cảnh gắn vào một dòng chữ (`"at"`) và dùng tranh khác trong cùng trang (`"pic"`); 11 trang của tập 4 đã viết lại máy quay. Vá tại chỗ, không cần GPU: `G_p26b` (túp lều trong khe hở), `G_p27` (ngôi nhà trên Bức Tường), `G_p28` và `G_p31b` (Maud thôi cười), `G_p28b` (bỏ đống củi). Còn thiếu vì chưa có tranh: lũ trẻ và bột trên bàn (28), bé gái ôm nồi (30), dân làng ăn bánh, lão Tibb nhận bánh, cậu bé (31); 23 bức đã soạn thành bài book-14 nhưng Kaggle từ chối vì hết hạn mức GPU tuần. Tập 1, 2, 3 và 5 chưa soát theo từng dòng.

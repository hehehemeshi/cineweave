# Đặc tả hồ sơ tác giả (2026-12-12)

Đây là bản đặc tả để bạn đọc và quyết. Chưa có gì được xác nhận, và chưa có code. Chưa có kho văn của tác giả nào, nên
mọi ví dụ dưới đây đều **tự bịa** để minh hoạ cách ghi, không phải trích từ tác giả thật.

## 0. Tóm tắt trong một trang

- **Hồ sơ tác giả là gì.** Đó là một thư mục nhỏ, nằm cạnh các thế giới, ghi tác giả **viết thế nào**: cách đặt tên,
  lối kể, cách dựng cảnh, cách dùng quy ước của thể loại, và những dấu hiệu giọng riêng. Memory hiện có chỉ ghi
  **viết cái gì**: thế giới, nhân vật, cảnh.
- **Mỗi mục trong hồ sơ là một nhận định có nguồn.** Mỗi mục kèm ít nhất vài câu trích nguyên văn: tác phẩm nào, chỗ
  nào, câu nào. Mục không có nguồn thì không được vào thẻ cảnh.
- **Tách giọng tác giả khỏi giọng thể loại bằng ba lớp:** lớp *thể loại* (điều nhiều tác giả cùng làm), lớp *tác giả*
  (điều tác giả này làm khác người khác) và lớp *tác phẩm* (điều chỉ có trong một cuốn). Một mục chỉ được gắn nhãn "của
  tác giả" khi nó lặp lại ở ít nhất hai tác phẩm của người đó **và** khác với tác giả còn lại cùng thể loại, khác với
  kho đối chiếu.
- **Mỗi thế giới chỉ theo một tác giả.** Thẻ cảnh in hai khối riêng: "Giọng tác giả" và "Quy ước thể loại". Code không
  bao giờ cộng hay lấy trung bình hồ sơ của hai tác giả.
- **Kiểm có hai tầng.** Tầng code đếm được: độ dài câu, tỉ lệ lời thoại, từ chức năng, khuôn tên. Tầng người duyệt:
  cảnh có dựng đúng kiểu tác giả không, giọng có thật không. Bằng chứng cho thấy máy đo giọng bị chủ đề đánh lừa, và
  giám khảo LLM chỉ khớp vừa phải với người đọc; vì vậy người luôn có phần duyệt.
- **Phần lớn đặc tả phải chờ kho văn.** Định dạng, cách truy nguồn và cách kiểm có thể làm ngay. Giá trị thật của mọi
  mục, ngưỡng cảnh báo, và quyết định "mục này của tác giả hay của thể loại" đều phải chờ. Nếu kho văn là bản dịch thì
  phần đo đếm bị ảnh hưởng nhiều nhất (mục 7).

## 1. Hồ sơ nằm ở đâu trong memory

```
author-memory/
  corpus/works.json                 sổ tác phẩm: mỗi cuốn một dòng (mục 3)
  authors/<mã tác giả>/profile.json hồ sơ tác giả: các mục ở mục 2
  genres/<thể loại>/baseline.json   lớp thể loại: điều chung của nhiều tác giả cùng thể loại
  worlds/<thế giới>/world/meta.json thêm "author": "<mã tác giả>" bên cạnh "genre"
```

Hồ sơ nối với phần đã có như sau:

| Chỗ đã có | Bây giờ | Sau khi có hồ sơ |
|---|---|---|
| `rules.json` → `naming.pattern` | Một câu tạm ("Tên Hán-Việt hai chữ...") | Trỏ tới mục `naming` của hồ sơ; lệnh check kiểm tên trong thế giới theo khuôn đó |
| `rules.json` → `narrative_style` | Một câu tạm | Thẻ in khối "Giọng tác giả" lấy từ hồ sơ, mỗi dòng kèm mã mục |
| `rules.json` → `scene_patterns` | Rỗng | Lấy từ mục `scene` của hồ sơ |
| `loader.NOT_DEFINED` → "Khuôn dựng cảnh của tác giả (cần kho văn)" | Chưa có | Thành một phần trong bảng `parts`, có cột số mục có nguồn |
| `draft.py`: cảnh báo "tôi" ngoài lời thoại | Luật cứng | Lấy theo ngôi kể ghi trong hồ sơ. Tác giả kể ngôi thứ nhất thì luật này phải đảo ngược |
| Gói thể loại (`split-draft/authormem/packs/`) | Luật của thể loại | Hồ sơ ghi tác giả **dùng** những luật nào của gói, dùng nhiều hay ít (mục 2.4) |
| Trường `source` (`work`, `where`, `quote`) trên mọi mục | Đã có, chờ kho văn | Dùng đúng hình dạng này cho bằng chứng của hồ sơ |

## 2. Các mục của hồ sơ

Mỗi mục có cùng một khung:

```json
{
  "id": "nar.dialogue_tag",
  "kind": "narrative",
  "text": "Lời thoại mở bằng gạch ngang, ít khi có 'nói'; người nói lộ qua hành động ngay sau câu thoại",
  "layer": "author",
  "measure": {"name": "tỉ lệ câu thoại có động từ 'nói'", "value": 0.12, "range": [0.05, 0.2], "per": "câu thoại"},
  "evidence": [
    {"work": "w_a1", "where": "chương 3, đoạn 14", "quote": "<câu trích nguyên văn>"},
    {"work": "w_a2", "where": "chương 11, đoạn 2", "quote": "<câu trích nguyên văn>"}
  ],
  "contrast": "Tác giả B: tỉ lệ 0,41 (w_b1, w_b2)",
  "status": "draft"
}
```

- `layer` nhận một trong bốn giá trị: `genre`, `author`, `work`, `unsure` (xem mục 4).
- `measure` chỉ có ở mục đếm được. Mục chỉ mô tả bằng lời thì không có trường này.
- `contrast` ghi mục này khác tác giả kia (hoặc kho đối chiếu) ở chỗ nào. Không ghi được thì `layer` không được là
  `author`.
- `status` mặc định là `draft`. Mục chỉ thành `reviewed` khi bạn duyệt, giống quy ước của memory.

### 2.1 Khuôn đặt tên

Ghi riêng cho từng loại tên: người, ngoại hiệu, địa danh, môn phái hay dòng họ, chiêu thức hay câu thần chú, vật báu.

| Trường | Ví dụ (tự bịa) |
|---|---|
| Số chữ hay âm tiết | Tên người: 3 âm tiết (họ + đệm + tên) ở 80% nhân vật có tên |
| Thành phần hay gặp | Địa danh: 2 chữ Hán-Việt + 1 chữ chỉ loại (cốc, lĩnh, trấn). Trung cổ: tên + "of" + tên đất |
| Lớp nghĩa | Ngoại hiệu ghép một con vật và một màu ("Hắc ...", "... Hạc") |
| Ai được có tên | Lính, tiểu nhị không có tên, chỉ gọi theo việc làm |
| Tên cấm thêm | **Tên nhân vật và địa danh của chính tác giả** đều cấm, để writer không chép lại truyện gốc |

Cách dùng trong memory: lệnh check kiểm mọi tên trong thế giới theo khuôn này (số âm tiết, chữ chỉ loại); không khớp
thì chỉ cảnh báo, không chặn thẻ. Tên cấm của tác giả được cộng vào danh sách tên cấm của gói thể loại.

### 2.2 Lối kể

| Trường | Đo bằng gì | Ví dụ (tự bịa) |
|---|---|---|
| Ngôi kể và khoảng cách | Đọc và gắn nhãn tay trên một mẫu cảnh | Ngôi ba, bám một nhân vật mỗi cảnh; thỉnh thoảng người kể chen lời bình |
| Đại từ người kể dùng | Đếm "hắn, y, chàng, nàng, lão..." ngoài lời thoại | Nhân vật chính nam: "chàng" (không dùng "hắn") |
| Nhịp câu | Phân bố độ dài câu (số âm tiết): trung vị, độ lệch; tách theo cảnh đánh nhau và cảnh tả | Cảnh giao đấu: trung vị 9 âm tiết; cảnh tả: 24 |
| Tỉ lệ lời thoại | Tỉ lệ chữ nằm trong lời thoại trên tổng số chữ | 35–45% |
| Thói quen lời thoại | Cách mở lời thoại (gạch ngang hay ngoặc), động từ dẫn ("nói", "cười", "hừ"), lời thoại dài hay ngắn, có xen hành động không | Hiếm khi dùng "nói"; hay dùng "cười nhạt" |
| Từ chức năng | Tần suất 100–300 từ (hoặc âm tiết) hay gặp nhất, như "thì, mà, là, đã, những, cũng, lại" | Một vectơ số; dùng cho phép đo kiểu Delta (mục 4) |

Từ khoá học đã có trong KB (bậc tin "khoá học nói"; không có nguồn ngoài):
- "the-foundations-of-fiction:fof-m3-04": lời thoại mỗi nhân vật phải khác nhau đến mức đọc không cần tên cũng biết ai nói.
- "the-foundations-of-fiction:fof-m3-03": động từ dẫn thường là "said", động từ tả và trạng từ thì dùng ít.
- "the-foundations-of-fiction:fof-m3-06": giọng nói được gợi bằng chọn từ, cú pháp và nhịp hơn là bằng viết sai chính tả.
- "the-foundations-of-fiction:fof-m2-03": chọn vào đầu nhân vật nào thì giữ nhất quán.

Các nhận định trên là lời khuyên viết chung. Hồ sơ không chép chúng mà **đo xem tác giả thật làm gì**. Có thể tác giả
dùng động từ dẫn rất nhiều; khi đó hồ sơ ghi đúng như vậy, dù trái lời khoá học.

### 2.3 Khuôn dựng cảnh

Gắn nhãn tay trên một mẫu cảnh của mỗi tác phẩm (đề xuất: 20–30 cảnh mỗi cuốn, chọn rải đều, không chọn cảnh hay nhất).

| Trường | Ví dụ (tự bịa) |
|---|---|
| Cảnh mở bằng gì | Tả thời tiết 40%, hành động 35%, thoại 25% |
| Cảnh kết bằng gì | Câu treo về một người vừa xuất hiện; hiếm khi kết bằng lời bình |
| Độ dài cảnh, số cảnh mỗi chương | 1.500–3.000 chữ; 2–4 cảnh mỗi chương |
| Cách kể một trận đánh | Không đặt tên chiêu; tả qua mắt người đứng xem; kết thúc trong vài đoạn |
| Chuyển cảnh | Nhảy thời gian bằng một câu tả mùa |
| Chỗ đặt bí mật | Người đọc biết trước nhân vật ở khoảng một phần ba số cảnh có bí mật |

Cách dùng trong memory: thẻ cảnh in "Khuôn cảnh của tác giả" (cách mở, cách kết, độ dài) cạnh "Giá trị xoay" và
"Người đọc biết gì" đã có. Trường `scene_patterns` trong `rules.json` hiện rỗng; trường này sẽ trỏ về mục `scene`.

### 2.4 Quy ước thể loại theo cách tác giả dùng

Gói thể loại nói thể loại **cho phép** gì: võ công có tầng, ân oán, lời thề với chúa, phép có giá. Hồ sơ nói tác giả
này **dùng** những thứ đó ra sao.

| Quy ước (từ gói) | Câu hỏi cho hồ sơ | Ví dụ (tự bịa) |
|---|---|---|
| Võ công có tầng, có tên chiêu | Tác giả có đọc tên chiêu ra không? Bao lâu một lần? | Tác giả A đặt tên chiêu ở 1/10 trận; tác giả B ở gần mọi trận |
| Ân oán, báo thù cho sư môn | Báo thù có được kể là đúng không, hay luôn có cái giá? | A: báo thù luôn làm mất một thứ khác |
| Chính / tà | Tác giả giữ ranh giới này hay xoá nó? | A: phe "tà" hay có người tốt |
| Trung cổ: lời thề, Giáo hội | Bội thề bị kể như tội hay như lựa chọn? Có cảnh lễ nghi dài không? | B: cảnh lễ luôn bị cắt ngắn |
| Trung cổ: phép có giá | Phép xuất hiện bao lâu một lần? Cái giá có được kể ra không? | A: phép chỉ xuất hiện 2 lần trong cả cuốn |

Cách dùng trong memory: mỗi quy ước trong hồ sơ ghi mã tính năng của gói (ví dụ `wuxia.skill_names`,
`medieval.magic`) và một mức: `often`, `rare` hoặc `never`. Thẻ cảnh dùng mức này để bỏ bớt chi tiết. Ví dụ tác giả
ghi `never` cho tên chiêu thì thẻ in "Thính Tuyết Kiếm tầng 2" nhưng ghi thêm "không đọc tên chiêu trong lời kể".

### 2.5 Dấu hiệu giọng

Đây là những thứ làm người đọc nhận ra tác giả: cụm từ ruột, kiểu so sánh, hình ảnh lặp (gió, tuyết, chuông), câu
cảm thán, lời bình xen vào của người kể, thành ngữ hay dùng, cách tả mắt hay tay.

Mỗi dấu hiệu ghi ba thứ:
1. **Tần suất** trên 10.000 chữ, đo ở từng tác phẩm.
2. **Trần**: số lần tối đa trên 10.000 chữ. Writer bắt chước thường lạm dụng đúng những dấu hiệu dễ thấy, nên dấu hiệu
   nào cũng cần trần.
3. **Ngữ cảnh**: dấu hiệu xuất hiện ở loại cảnh nào. Ví dụ chỉ trong cảnh chia tay.

## 3. Nguồn: mỗi mục nối về câu văn thế nào

**Sổ tác phẩm `corpus/works.json`.** Mỗi cuốn một dòng:

```json
{"id": "w_a1", "author": "a_x", "title": "...", "genre": "wuxia", "language": "vi",
 "original_language": "zh", "translator": "...", "edition": "NXB ..., năm ..., bản số hoá ...",
 "words": 412000, "file": "corpus/a_x/w_a1.txt", "segmenting": "chương theo tiêu đề; đoạn theo dòng trống"}
```

**Toạ độ `where` phải trỏ được tới chính xác một chỗ.** Ghi "chương 3, đoạn 14" theo cách chia đã ghi trong
`segmenting`, không ghi số trang (số trang đổi theo bản in). Lệnh kiểm nguồn sẽ mở file, đến đúng chỗ ấy, và kiểm câu
trích có nằm nguyên văn ở đó không. Đây cũng là cách công cụ đọc bài báo kiểm số liệu: câu trích phải có thật trong văn bản.

**Số trích tối thiểu.** Mục `layer: author` cần trích từ ít nhất 2 tác phẩm. Mục chỉ có trích từ 1 tác phẩm thì là
`work`. Mục đo đếm được thì `measure` là bằng chứng chính; câu trích chỉ là ví dụ cho người duyệt xem.

**Nối với các mục của memory.** Thế giới dùng mục của hồ sơ bằng mã, ví dụ `"style_refs": ["nar.dialogue_tag"]` trong
cảnh hay trong `rules.json`. Lệnh `parts` đếm số mục hồ sơ có nguồn và số mục đã duyệt, giống các phần khác. Khi thẻ
in một dòng giọng, nó in kèm mã mục. Nhờ vậy, khi bạn thấy dòng nào sai, bạn lần ngược được về câu văn gốc.

**Không có văn gốc thì không trích.** Không có kho văn thì để `evidence` rỗng và `status: draft`. Không được dựng câu
trích từ trí nhớ của mô hình. Đây là cùng lỗi mà công cụ đọc bài báo được làm ra để chặn: con số lấy từ đoạn tóm tắt rồi
được báo như đã đọc.

## 4. Một tác giả và thể loại: tách hai giọng thế nào

### 4.1 Bằng chứng (đã đọc gì, tin đến đâu)

KB **không có** nhận định nào về đo văn phong (stylometry) hay xác định tác giả. Tôi đã tra ba câu hỏi và chỉ nhận về
nhận định không liên quan. Vì thế tôi đọc bốn nguồn theo khung đọc bài báo. Thẻ đọc nằm ở
`research/2026-12-12-the-bai-bao/`.

| Nguồn | Đọc đến đâu | Điều dùng ở đây |
|---|---|---|
| Eder, *Short samples in authorship attribution: a new approach*, DH 2017 (bài tóm tắt mở rộng 4 trang) | Toàn bài; số liệu kiểm bằng mắt, không kiểm bằng máy | Bài báo cho biết với nhiều tiểu thuyết, dưới 2.000 chữ là đủ để nhận ra tác giả. Con số trước đó là khoảng 5.000 chữ (Eder 2015; nguồn này tôi chưa đọc). Nhưng mức ấy "chỉ đúng với văn bản có tín hiệu tác giả rõ". Có cuốn không bao giờ nhận ra được, dù mẫu dài bao nhiêu. Giọng tác giả có lúc "bị che bởi tín hiệu khác như thể loại, giới, thời kỳ, hay bản dịch". Dùng danh sách từ ngắn hơn thì cần mẫu dài hơn. Ngữ liệu: 100 tiểu thuyết tiếng Anh của 33 tác giả, và 100 tiểu thuyết tiếng Ba Lan. |
| Schöch, Dudar, Fileva, Šeļa, *Multilingual Stylometry…*, CHR 2024 | Toàn bài, có phụ lục; số liệu kiểm bằng mắt | Bài báo cho biết bản dịch máy làm độ chính xác giảm. Ví dụ tiếng Hungary: từ 0,86 xuống 0,6–0,7 với mẫu dài, và từ 0,8 xuống 0,4–0,5 với mẫu ngắn hơn. Mức giảm khác nhau theo cặp ngôn ngữ: tiếng Pháp giảm dưới 0,1 với mẫu dài. Dùng cả cuốn thì luôn tốt hơn dùng mẫu. Dùng quá khoảng 300–800 từ hay gặp nhất thì kết quả kém đi. Chính tác giả bài báo nói mức giảm có thể do dùng một máy dịch duy nhất, và chưa thử bản dịch của người. |
| Fincke, Boschee, *Separating Style from Substance*, arXiv 2408.05192 | Khung bài + mục dữ liệu, mục bàn luận; số liệu kiểm bằng máy | Bài báo cho biết nhận ra tác giả khi hai văn bản khác thể loại khó hơn nhiều so với khi cùng thể loại. Hệ tốt nhất đạt 0,664 khi cùng thể loại và 0,367 khi khác thể loại (Success@8, bảng 1). Ghép các cặp văn bản cùng tác giả nhưng **khác chủ đề** buộc mô hình học văn phong thay vì học chủ đề. Vectơ của họ "vẫn mang một phần đặc điểm thể loại". Dữ liệu là thể loại trên mạng (tin, đánh giá, diễn đàn), không phải tiểu thuyết. |
| Wang và cộng sự, *Catch Me If You Can? Not Yet…*, arXiv 2509.14543 | Khung bài + mục kết quả, mục thử thêm; số liệu kiểm bằng máy | Bài báo cho biết LLM bắt chước giọng cá nhân từ vài mẫu thì kém ở văn tự do, và hay trôi về "giọng trung bình, chung chung". Thêm từ 2 đến 10 mẫu gần như không đổi kết quả. Máy nhận tác giả cho điểm cao cả khi không đưa mẫu nào, vì **chủ đề** trùng. Chọn mẫu theo chủ đề gần nhau lại làm kết quả kém đi. Văn bản là thư, tin, blog, không phải tiểu thuyết; không có người chấm. |

Thêm hai nhận định từ KB về giám khảo LLM (bậc "bài báo báo cáo"):
- "papers-memory:2609.32401:F12": trên truyện 14 chương, điểm của giám khảo LLM và điểm của người đọc tương quan vừa
  phải (Spearman 0,55), và giám khảo cho điểm cao hơn người trung bình 5,71 điểm.
- "papers-workflow:2410.02603:F16": giám khảo LLM khớp với người ở mức Spearman 0,62 theo hệ, 0,41 theo từng truyện.

Cách đo Burrows' Delta nói gọn như sau: lấy vài trăm từ hay gặp nhất; với mỗi từ, đổi tần suất trong từng văn bản
thành điểm z (so với trung bình của cả kho); khoảng cách giữa hai văn bản là trung bình độ chênh tuyệt đối của các điểm z.
Cosine Delta (Evert và cộng sự, được Schöch kể lại) đo góc giữa hai vectơ điểm z thay vì đo độ chênh. Phần mô tả này là
của tôi. Tôi **chưa đọc** bài gốc của Burrows (2002) hay của Evert (2017), nên không trích số nào từ đó.

### 4.2 Cách tách (đề xuất)

**Bước 1: dựng bốn nhóm văn bản.**

| Nhóm | Gồm gì | Ví dụ |
|---|---|---|
| A | Các tác phẩm của tác giả cần học | 2–3 cuốn của tác giả kiếm hiệp thứ nhất |
| B | Tác giả thứ hai cùng thể loại | 2–3 cuốn của tác giả kiếm hiệp thứ hai |
| R | Kho đối chiếu của thể loại: tác giả khác cùng thể loại, không cần bắt chước | 5–10 cuốn kiếm hiệp của nhiều người |
| O | Thể loại kia | Các cuốn trung cổ |

Lý do phải có R: với chỉ hai tác giả mỗi thể loại, điều A làm khác B có thể chỉ là tật riêng của B, không phải của A.
Không có R thì mọi mục chỉ được ghi `contrast: "so với B"`, và `layer` để `unsure` hoặc `author (so với B)`.

**Bước 2: gắn lớp cho từng mục.**

| Kết quả đo | Lớp |
|---|---|
| A, B và R giống nhau, và khác O | `genre` |
| Ổn định qua các cuốn của A (gồm cả cuốn khác chủ đề), và khác B và R | `author` |
| Chỉ có ở một cuốn của A | `work` |
| A khác B nhưng R không có, hoặc A dao động giữa các cuốn | `unsure` |

Ví dụ (tự bịa):
- "Cảnh giao đấu câu ngắn" có ở cả A, B và R → `genre`.
- "Không bao giờ đọc tên chiêu" chỉ có ở A, đúng trong cả 3 cuốn → `author`.
- "Mở chương bằng một câu thơ" chỉ có trong cuốn đầu → `work`.

Theo bài của Fincke và Boschee, phép so sánh nên cố ý ghép các cuốn **khác chủ đề** của cùng tác giả. Như vậy điều đo
được là giọng, không phải đề tài.

**Bước 3: kiểm tổng bằng Delta.** Cắt mỗi cuốn thành đoạn khoảng 5.000 chữ, rồi kiểm theo kiểu bỏ ra một cuốn: đoạn
của cuốn bị bỏ ra có gần A hơn B và R không?
- Nếu có: tín hiệu tác giả rõ, có thể dùng từ chức năng làm mục `author`.
- Nếu không: giọng của A bị thể loại che, như trường hợp Eder mô tả. Khi đó **không** dùng vectơ từ chức năng làm mục
  của tác giả; hồ sơ chỉ dựa vào các mục định tính (cảnh, tên, cách dùng quy ước) mà người đã duyệt.

**Bước 4: giữ hai giọng không trộn vào nhau.**
- Thế giới ghi đúng một `author`. Thẻ cảnh in "Giọng tác giả" (chỉ mục `author` của người đó) và "Quy ước thể loại"
  (mục `genre`) thành hai khối, có nhãn rõ.
- Mục `work` không vào thẻ, trừ khi bạn chọn bắt chước riêng cuốn đó.
- Mục `unsure` chỉ vào thẻ khi bạn đã duyệt từng mục.
- Không có lệnh nào cộng hồ sơ A với hồ sơ B. Muốn viết theo B thì dùng thế giới khác, hoặc đổi `author`.

### 4.3 Cần bao nhiêu chữ

Bằng chứng không cho một con số an toàn. Đây là mức tôi đề xuất, và lý do của từng mức:

| Việc | Mức đề xuất | Dựa vào |
|---|---|---|
| Mỗi đoạn để đo Delta | Khoảng 5.000 chữ; thử thêm 2.000 chữ để xem đường tăng | Eder: dưới 2.000 là đủ với nhiều cuốn nhưng không phải tất cả; Schöch: mẫu dài hơn luôn tốt hơn, cả cuốn là tốt nhất |
| Mỗi tác giả | Ít nhất 2 cuốn, tốt nhất 3, khác chủ đề | Cần ít nhất 2 cuốn mới tách được lớp tác giả khỏi lớp tác phẩm (đây là suy luận của tôi); Fincke và Boschee: so sánh khác chủ đề |
| Số từ hay gặp nhất | Thử 100–500; không đi quá vài trăm | Schöch: kết quả kém đi khi vượt khoảng 300–800 từ |
| Kiểm một bài writer viết bằng Delta | Chỉ khi bài dài ít nhất cỡ một chương (vài nghìn chữ), hoặc gộp nhiều cảnh | Một cảnh 1.000–2.000 chữ là quá ngắn theo Eder; với cảnh ngắn chỉ kiểm các chỉ số đơn giản |
| Mẫu cảnh để gắn nhãn tay | 20–30 cảnh mỗi cuốn | Ước lượng của tôi; chưa có nguồn |

## 5. Kiểm: mỗi mục kiểm thế nào, người duyệt gì

| Mục | Code kiểm (thêm vào `draft-check` hay `check`) | Khi nào | Người duyệt |
|---|---|---|---|
| Khuôn tên | Tên mới trong thế giới: đúng số âm tiết, đúng chữ chỉ loại. Lệch thì cảnh báo. Tên của chính tác giả thì báo lỗi | `check` | Tên có "nghe như" tác giả không |
| Ngôi kể, đại từ | Đại từ người kể dùng ngoài lời thoại có nằm trong danh sách của hồ sơ không; luật "tôi" đổi theo ngôi kể | `draft-check` mỗi cảnh | Khoảng cách kể có đúng không (người kể có xen lời bình đúng kiểu không) |
| Nhịp câu | Trung vị độ dài câu của bài viết nằm trong khoảng của hồ sơ, tách theo loại cảnh (đánh nhau hay tả). Ngoài khoảng thì cảnh báo | `draft-check` mỗi cảnh | Nhịp có tự nhiên không, có máy móc theo con số không |
| Tỉ lệ thoại, động từ dẫn | So với khoảng của hồ sơ; cảnh báo | `draft-check` | Lời thoại có phân biệt được từng nhân vật không (khoá học: fof-m3-04) |
| Từ chức năng (Delta) | Bài viết (gộp đủ vài nghìn chữ) phải gần A hơn B, và gần A hơn bản viết **không có hồ sơ** của cùng các cảnh. Bản không hồ sơ là để đo trôi về "giọng chung chung" mà Wang và cộng sự mô tả | Sau mỗi chương | Đọc đoạn mà máy cho là "giống A", xem có giống thật không |
| Khuôn cảnh | Kiểm được phần có nhãn: cảnh mở và kết bằng loại gì (LLM gắn nhãn, người xem lại một phần), độ dài cảnh | Mỗi cảnh | Cách dựng có đúng kiểu tác giả không; phần này người quyết |
| Quy ước thể loại | Mục ghi `never` mà bài viết vẫn có thì cảnh báo. Ví dụ một tên chiêu có trong `uses_skills` bị đọc ra trong lời kể | `draft-check` | Quy ước dùng có đúng tinh thần tác giả không |
| Dấu hiệu giọng | Đếm trên 10.000 chữ; vượt trần thì cảnh báo; thiếu hẳn qua nhiều chương thì cảnh báo nhẹ | Sau mỗi chương | Dấu hiệu có bị lạm dụng thành tật không |
| Nguồn của mục | Câu trích có nằm nguyên văn ở `where` trong file của `work` không; mục `author` có trích từ ít nhất 2 cuốn không | Khi sửa hồ sơ | Câu trích có thật sự minh hoạ đúng mục không |

Hai nguyên tắc cho phần kiểm:
- **Code chỉ cảnh báo, không chặn thẻ.** Giọng không phải luật cứng như "người chết không có mặt". Chỉ hai trường hợp
  là lỗi: dùng tên của chính tác giả, và mục không có nguồn mà lại được đưa vào thẻ.
- **Không để máy đo hay giám khảo LLM tự quyết.** Máy nhận tác giả bị chủ đề làm cho điểm cao (Wang và cộng sự). Giám
  khảo LLM khớp với người ở mức vừa phải, và hay cho điểm cao hơn người (2609.32401:F12, 2410.02603:F16). Vì vậy mỗi
  chương cần một người đọc ít nhất vài đoạn và ghi đồng ý hay không với máy. Sổ đồng ý này cho biết sau bao lâu thì có
  thể tin máy hơn.

## 6. Phần nào chờ kho văn

| Phần | Làm được ngay | Chờ kho văn |
|---|---|---|
| Định dạng `profile.json`, `works.json`, `baseline.json` | Có | |
| Lệnh kiểm nguồn (câu trích có nằm ở `where` không) | Có, thử trên một văn bản bất kỳ | |
| Bộ đếm: độ dài câu, tỉ lệ thoại, từ chức năng, Delta (chỉ thư viện chuẩn) | Viết và thử được trên văn bản mẫu | Ngưỡng và khoảng thật |
| Khối "Giọng tác giả" trên thẻ, luật "tôi" theo ngôi kể | Viết được với hồ sơ rỗng | Nội dung |
| Mọi giá trị trong mục 2 (tên, nhịp, cảnh, quy ước, dấu hiệu) | | Chờ |
| Gắn lớp `genre` / `author` / `work` | | Chờ, và cần thêm kho đối chiếu R |
| Kiểm Delta có tách được A với B không | | Chờ; nếu không tách được thì đổi cách làm (mục 4.2, bước 3) |
| Danh sách từ chức năng tiếng Việt và cách tách từ | Có thể bắt đầu bằng âm tiết | Chờ để xem đếm theo âm tiết có đủ hay phải tách từ |
| Mẫu cảnh gắn nhãn tay | | Chờ |

Một việc cần bạn quyết trước khi có kho văn: **danh sách tác giả, và mỗi tác giả những cuốn nào**. Với kho đối chiếu R
cũng vậy: nên lấy những ai.

## 7. Nếu kho văn là bản dịch thay vì bản gốc

Trường hợp này rất có thể xảy ra: kiếm hiệp dịch từ tiếng Trung, trung cổ dịch từ tiếng Anh hay tiếng Pháp.

**Điều gì đổi:**
1. **Từ chức năng và nhịp câu phần lớn là của người dịch.** Các từ "thì, mà, là, đã" do người dịch chọn. Schöch và
   cộng sự đo được độ chính xác giảm với bản dịch máy. Với bản dịch của người, bài ấy chỉ kể lại (chưa thử) rằng khi có
   nhiều người dịch, tín hiệu tác giả thường mạnh hơn tín hiệu người dịch, nhưng vẫn nhận ra được dấu riêng của người
   dịch. Tôi chưa đọc các nguồn gốc của nhận định này.
2. **Tên riêng đi qua quy ước phiên âm.** Tên Hán-Việt trong truyện dịch phản ánh cách dịch, không phải cách tác giả
   đặt chữ Hán. Khuôn tên vẫn dùng được (vì writer viết tiếng Việt), nhưng phải ghi rõ đó là khuôn "qua bản dịch".
3. **Mục định tính ít bị ảnh hưởng.** Cách dựng cảnh, cách dùng quy ước thể loại, số cảnh mỗi chương, ai biết bí mật
   lúc nào đều là của tác giả, và đi qua bản dịch gần như nguyên vẹn. Đây là suy luận của tôi, chưa có số đo.

**Phải làm thêm:**
- Ghi `translator` và `edition` cho mỗi cuốn (đã có trong `works.json` ở mục 3).
- Mỗi mục đo đếm thêm một nhãn: `stable_across_translators`. Có ít nhất hai cuốn của cùng tác giả do hai người khác
  nhau dịch thì so sánh: mục giữ nguyên qua hai người dịch thì nhiều khả năng của tác giả; mục đổi theo người dịch thì
  ghi `layer: translation`.
- Nếu tìm được bản dịch của **cùng người dịch** cho tác giả khác, thêm chúng làm nhóm đối chiếu người dịch.
- **Bạn cần chọn mục tiêu:** bắt chước "tác giả X qua bản dịch của Y" (giọng tiếng Việt mà người đọc Việt quen) hay
  "tác giả X" nói chung. Nếu chọn cách đầu thì giọng người dịch là một phần của mục tiêu, và không cần tách nó ra.

**Nếu kho văn là bản gốc (tiếng Trung, Anh, Pháp) mà writer viết tiếng Việt:**
- Từ chức năng và nhịp câu đo ở bản gốc **không** áp được vào bài tiếng Việt. Schöch và cộng sự cho thấy đặc trưng tốt
  nhất đổi theo ngôn ngữ, và kết quả trên bản dịch khác với kết quả trên bản gốc. Chỉ những mục không phụ thuộc ngôn
  ngữ mới chuyển sang được: cảnh, quy ước, cấu trúc tên, tỉ lệ thoại.
- Kiểm Delta trên bài viết tiếng Việt khi đó cần một kho tiếng Việt khác làm mốc (ví dụ bản dịch có sẵn). Không thì bỏ
  phép kiểm này.
- `draft.py` hiện có luật riêng của tiếng Việt ("tôi", lặp 8 âm tiết). Đây là luật ngôn ngữ, không phải luật thể loại.
  Tôi đã ghi điều này trong `split-draft/CUT.md`, điểm chưa chắc số 4.

## 8. Rủi ro và điều tôi chưa chắc

- Chỉ 1–2 tác giả mỗi thể loại là rất ít. Không có kho đối chiếu R thì phần lớn mục sẽ rơi vào `unsure`. Đó là kết quả
  đúng, không phải lỗi của cách làm.
- Có thể Delta không tách được A với B (Eder có cuốn không bao giờ nhận ra được). Kế hoạch dự phòng đã ghi ở bước 3.
- Bốn nguồn tôi đọc đều đo việc **nhận ra** tác giả, không đo việc **viết giống** tác giả, trừ bài của Wang. Bài này
  lại về thư và blog, không về tiểu thuyết. Chưa có bằng chứng rằng kiểm Delta trên bài writer viết làm văn hay hơn
  theo mắt người đọc.
- Các số tôi đề xuất (20–30 cảnh mỗi cuốn, trần cho dấu hiệu giọng, 2–3 cuốn mỗi tác giả) là ước lượng của tôi; mục
  4.3 ghi rõ số nào có nguồn và số nào không.

## Nguồn

Thẻ đọc bài báo (đọc theo khung `paper-skeleton`), trong `research/2026-12-12-the-bai-bao/`:
- `2509.14543.md`: Wang và cộng sự 2025, arXiv. Đọc khung bài + các mục kết quả, khoảng 50% bài chính. Số liệu và câu
  trích đã kiểm bằng máy, không có chỗ nào sai.
- `2408.05192.md`: Fincke và Boschee 2024, arXiv. Đọc khung bài + các mục dữ liệu và bàn luận, khoảng 40%. Đã kiểm bằng
  máy, không có chỗ nào sai.
- `eder-2017-short-samples.md`: Eder, DH 2017. Đọc toàn bài; số liệu kiểm bằng mắt (bản PDF không trích được chữ).
- `schoech-2024-multilingual.md`: Schöch và cộng sự, CHR 2024. Đọc toàn bài; số liệu kiểm bằng mắt.

Nhận định trong KB (`study/kb-v2`):
- Bậc "khoá học nói": the-foundations-of-fiction:fof-m3-03, fof-m3-04, fof-m3-06, fof-m2-03.
- Bậc "bài báo báo cáo": papers-memory:2609.32401:F12, papers-workflow:2410.02603:F16.
- KB không có gì về đo văn phong. Tôi không sửa KB.

Nguồn chỉ được kể lại, tôi chưa đọc: Burrows 2002, Eder 2015, Evert và cộng sự 2017, Rybicki 2012, Rybicki và Heydel
2013. Đặc tả không lấy số liệu nào từ các nguồn này.

# author-memory

Tầng memory cho writer mô phỏng tác giả: giữ "viết cái gì" ở ngoài model, cắt cho mỗi cảnh một thẻ.
Chỉ dùng thư viện chuẩn của Python.

## Cấu trúc

Mỗi phần của memory là một file nhỏ, sửa riêng được:

| Thư mục trong `worlds/<tên>/` | Mỗi file là một phần |
|---|---|
| `world/` | `meta` (thể loại, lịch), `places` (vùng, địa điểm, đường đi), `factions`, `power` (võ công, phép), `items`, `secrets`, `rules` (luật cứng, tên cấm, lối kể), `themes`, `society`, `prehistory` |
| `characters/` | Mỗi nhân vật một file: giới tính và đại từ, muốn gì, vết thương, giọng nói, ngoại hình và thói quen (`look`), cung phát triển (`arc`: niềm tin lúc đầu và lúc cuối), trạng thái ban đầu |
| `journey/` | `journey.json` (chủ đề, điểm đầu, điểm cuối), `chapters.json` (chương: tên, các cảnh, kết bằng gì), `threads.json` (tuyến truyện và câu hỏi của tuyến), `twists.json` (cú lật: người đọc tin gì, sự thật, bí mật đứng sau, ít nhất 3 manh mối ở 2 cảnh trước đó kèm cách đọc vô hại, cảnh lật, nó đổi lựa chọn gì; code kiểm `TWIST_*`; không in lên thẻ của người viết; thêm 2026-12-22), mỗi chặng một file `stage-NN.json` chứa các cảnh; mỗi cảnh có chỗ cụ thể, tuyến, tâm trạng vào và ra (`mood`), người không tên (`extras`), sự kiện. Sự kiện có thể có `"key": true` (sự kiện then chốt: bản viết thiếu nó thì không được chọn, khi còn bản khác có; thêm 2026-12-15) |
| `drafts/` | Tuỳ chọn: `<mã cảnh>.txt` là bài đã viết; thẻ của cảnh sau sẽ kèm đoạn cuối nguyên văn |

Code cũng chia theo việc, trong thư mục `authormem/`:

| File | Việc |
|---|---|
| `loader.py` | Đọc thế giới từ các file nhỏ; liệt kê các phần |
| `state.py` | Chạy lại các thay đổi để tính bảng trạng thái |
| `checks.py` | Bộ kiểm: lỗi và cảnh báo |
| `card.py` | Cắt và trình bày thẻ cảnh |
| `draft.py` | Kiểm nhanh bài viết |
| `report.py` | In bảng trạng thái cho người đọc |
| `cli.py`, `base.py` | Dòng lệnh; hằng số dùng chung |
| `genre.py` | Chọn gói thể loại theo `meta.genre`; danh sách tên một gói được phép có |
| `packs/wuxia.py`, `packs/medieval.py`, `packs/faery.py` | Gói kiếm hiệp, gói trung cổ pha phép hiếm, gói cổ tích hai xứ (lối Dunsany; xây trên gói trung cổ) |

`memory.py` chỉ là cửa vào. Có 114 test, chạy bằng `python3 -m unittest discover -s tests`:

| File | Số test | Chạy trên |
|---|---|---|
| `tests/test_memory.py` | 69 | `sample-wuxia` (bộ test cũ, không sửa chữ nào) |
| `tests/test_medieval.py` | 39 | `sample-medieval`: gói trung cổ và các phần lõi mới |
| `tests/test_core_wuxia.py` | 6 | `sample-wuxia`: các phần lõi mới cũng chạy cho kiếm hiệp |

Hai thế giới mẫu:
- `sample-wuxia` là một truyện trọn vẹn: 6 chặng, 12 cảnh, 7 chương, có kết (`"complete": true`), qua bộ kiểm với
  0 lỗi, 0 cảnh báo. Đã duyệt.
- `sample-medieval` là bản nháp 3 chặng, 4 cảnh, truyện chưa kết (`"complete": false`), qua bộ kiểm với 0 lỗi,
  0 cảnh báo. **Chưa duyệt**: muốn cắt thẻ phải thêm `--allow-draft`.

Các bảng trạng thái (ma trận quan hệ và ân oán, ma trận hiểu biết có cột người đọc, niềm tin sai, sức mạnh, vật phẩm, thế lực, sổ cài cắm, ký ức, câu hỏi
còn mở, thời gian) không lưu ở đâu cả: chúng được tính bằng cách chạy lại các thay đổi đến cảnh cần xem.

## Lõi và gói thể loại

Code chia hai phần:
- **Lõi**: những gì truyện thể loại nào cũng cần (nơi chốn, thời gian, bí mật, quan hệ, lời thề, sức mạnh có giới hạn
  và có giá...). Chữ trên thẻ ở lõi là chữ trung tính, như "sức mạnh", "danh tiếng".
- **Gói thể loại**: mỗi gói là một file Python thường trong `authormem/packs/`, gồm vài bảng dữ liệu và vài hàm có tên
  cố định. Danh sách tên nằm ở đầu `authormem/genre.py`. Gói không có tên nào thì lõi bỏ qua tên đó. Không có cơ chế
  đăng ký hay plugin.

**Thế giới chọn gói** bằng trường `genre` trong `world/meta.json`:

```
{"meta": {"genre": "medieval", "calendar": {...}}}
```

- Có ba gói: `wuxia` (kiếm hiệp), `medieval` (trung cổ pha phép hiếm) và `faery` (cổ tích hai xứ).
- Không ghi `genre` thì chỉ chạy phần lõi, kèm cảnh báo `GENRE`.
- Ghi một thể loại không có thì báo lỗi `GENRE`.

| | Lõi | Gói kiếm hiệp | Gói trung cổ |
|---|---|---|---|
| Chữ trên thẻ | "sức mạnh", "bậc", "danh tiếng" | "võ công", "tầng", "tiếng trên giang hồ" | "tài nghệ và phép", "tiếng trong xứ" |
| Báo thù cho ai (`for`) | `self`, `family`, `friend`, `justice` | thêm `school` (sư môn) | thêm `lord` (chúa công), `house` (dòng họ), `church` (Giáo hội) |
| Kiểu lời thề (`kind`) | sổ lời thề, giải, bội; không bó kiểu | `brotherhood` (kết nghĩa), `blood_oath` (thề độc), `to_master` (hứa với thầy), `secrecy` (thề giữ bí mật môn phái) | `fealty` (trung thành chư hầu), `vow` (lời nguyện), `love_service` (phục vụ quý bà) |
| Cách truyền (`transmission.by`) | so họ/nhà khi `by: family` | `master`, `family`, `manual` | `master`, `squire` (làm cận vệ), `family` (dòng máu), `church` |
| Họ/nhà của nhân vật | trường `house` | không có `house` thì lấy chữ đầu tên (Khuất Bá Lâm) | phải ghi `house` |
| Cách biết (`how`) | `saw`, `told`, `inferred`, `overheard` | | thêm `confession` (nghe xưng tội; tự động bị buộc giữ kín) |
| Tước đứng trước tên | danh sách `naming.titles` của thế giới | | `Ser`, `Cha`, `Sơ`, `Lãnh chúa`, `Phu nhân`, `Ngài`, `Thánh` |
| Tên cấm | chỉ ở `naming.banned_names` trong `rules.json` của từng thế giới (gói không có danh sách riêng) | | |
| Phép kiểm riêng | luật "phải giữ vật": `WEAPON`, `NEEDS_ITEM`, `MANUAL` | | thái ấp, tước vị, phép hợp đạo hay tà thuật, nghi thức, kiêng đánh nhau ngày lễ |

**Đổi tên trường khi gộp** (so với bản cắt thử `split-draft`, ghi lại ở `research/2026-12-12-ban-cat-thu-CUT.md`):

| Trước | Bây giờ | Lý do |
|---|---|---|
| thay đổi `oath` với `vassal`, `lord` | `oath` với `who`, `to`, `kind`, `act` | lời thề vào lõi, không chỉ là chư hầu |
| `initial.sworn_to` | `initial.oaths: [{"to", "kind", "text"}]` | như trên |
| `held_by` của địa điểm | `controlled_by` (nhận cả nhân vật) + thay đổi `hold`; thái ấp ghi riêng ở `fief` | người đang giữ đất khác người được ban đất |
| thay đổi `toll` | `cost_paid` | giá đã trả vào lõi |
| `magic.uses`, `magic.per_days` | `uses: {"times", "per_days"}` của sức mạnh, cộng `pay_each_use: true` | giới hạn và giá vào lõi |
| `transmission.by: "blood"` + `house` | `by: "family"` + `family` | một cách ghi cho cả hai gói |
| `transmission.by: "order"` | `by: "church"` | theo bảng chỗ hỏng, dòng 5 |
| báo thù cho `faith` | `church`; thêm `house` | theo bảng chỗ hỏng, dòng 11 |
| `worlds/fixture-medieval` | bỏ; test chạy trên `sample-medieval` | bạn chọn |

Thế giới `sample-medieval` đã chuyển sang các tên trên. Những chỗ nó từng phải ép (bảng "Chỗ tôi đã ép" trong
`research/2026-12-12-cho-khuon-hong.md`) nay ghi bằng cấu trúc riêng: phép và kiếm không còn tầng, lễ thề là `oath`,
Hollin đổi chủ bằng `hold`, ấn tín là `how: "confession"`, giá đã trả là `cost_paid`.

### Memory của tác giả (`authors/<mã>/`)

Memory của tác giả nào chỉ lấy từ sách của chính người đó. Truyện mới chỉ được xem thư viện của tác giả mà adapter đã học; thế giới nối tới hai tác giả bị cảnh báo `AUTHOR_MIX`. Dunsany có 34 khuôn dựng cảnh (nhóm: place, person, beast, time, making, telling) và 17 lối dựng thế giới, đều là bản nháp, câu trích khớp với `data/dunsany-books/cards_house_fit.jsonl`.

Hai lớp logic: `needs` ghi khuôn cần memory có sẵn gì (thiếu thì cảnh báo `PATTERN_NEEDS` khi truyện đã xong); `chains` ghi khuôn nào dọn đường cho khuôn nào, theo thứ tự có thật trong một đoạn văn của ông (lời giải thích `why` là cách ta đọc, bản nháp).

### Gói `faery`: cổ tích hai xứ (lối Dunsany)

Chọn bằng `"genre": "faery"`. Nguyên liệu để tự ghép truyện mới (không phải cốt truyện) nằm ở `authors/dunsany/elements.json`; rút thử: `python3 scripts/draw_elements.py dunsany --seed 3`. Gói giữ mọi luật của gói trung cổ và thêm:

| Thành phần | Ghi ở đâu | Code kiểm |
|---|---|---|
| Các xứ, luật và nếp của từng xứ | `world/realms.json`: `realms` | mỗi vùng thuộc một xứ (`REALMS`) |
| Đường qua biên giới | `crossings` (ngày mở, số ngày đi) | sang xứ khác phải có đường đang mở (`CROSSING`) |
| Điều ước và mặt kia của nó | `wishes`; đổi `wish_granted`, `wish_turned` | `WISH`, `WISH_OPEN`, `WISH_FLAT` |
| Món để lại làm giá | `left`; đổi `leave`, `leave_end` | vật xứ lạ phải được trả giá (`UNPAID`); người để lại không tự khép được (`LEFT`) |
| Luật xứ lạ rò sang | đổi `spill`, `spill_end` | chỉ hết khi vật đã mất (`SPILL`, `SPILL_OPEN`) |
| Kinh ngạc hai chiều | đổi `wonder` | cả hai bên đều phải thấy lạ (`WONDER_ONE_WAY`) |
| Hình ảnh trở lại | `motifs` | ít nhất hai cảnh có thật (`MOTIF`) |

Chưa có: thời gian hai xứ trôi lệch (chỉ ghi chữ), biên giới tự dời chỗ, các thần kiểu Pegana, xứ trong mơ.

## Lệnh

```
python3 memory.py craft worlds/sample-wuxia      # soi thế giới nghèo ở đâu (lời khuyên)
python3 memory.py parts worlds/sample-wuxia      # các phần và tình trạng từng phần
python3 memory.py check worlds/sample-medieval
python3 memory.py check worlds/sample-wuxia
python3 memory.py state worlds/sample-wuxia --before s4-1
python3 memory.py card  worlds/sample-wuxia s3-1 --allow-draft --format lines   # hoặc brief, json
python3 memory.py card  worlds/sample-wuxia s6-1 --allow-draft --budget 60       # bỏ bớt mục ít quan trọng
python3 memory.py history worlds/sample-wuxia items i_kiem_han                   # một giá trị đổi qua các cảnh
python3 memory.py draft-check worlds/sample-wuxia s3-1 bai-viet.txt --allow-draft
python3 -m unittest discover -s tests
```

Mỗi mục có `"status": "reviewed"` mới được coi là đã duyệt; không ghi thì là chưa duyệt. Lệnh `card` từ chối
mục chưa duyệt trừ khi có `--allow-draft`. Duyệt một cảnh hay một chặng là duyệt luôn mọi thứ nằm trong nó. Thế giới
mẫu được bạn cho đánh dấu duyệt toàn bộ ngày 2026-12-12, để dùng làm mẫu thử khuôn; đó không phải memory rút từ tác giả.

## Thẻ train và bộ đo (bước 2, 5, 6 của pipeline; thêm 2026-12-12)

Pipeline: tác phẩm gốc → (1) cắt đoạn → (2) mỗi đoạn một thẻ → (3–4) train QLoRA → (5) writer viết từ thẻ cắt từ
memory → (6) đánh giá. Phần này lo hai việc: thẻ ở bước 2 và bước 5 phải **cùng một khuôn**, và bước 6 có bộ đo bằng code.

### Thẻ train (`authormem/train_card.py`)

Một khuôn, một bộ kiểm, một cách in, dùng cho cả hai phía:

```
python3 memory.py card worlds/sample-wuxia s4-3 --format train --length 1200   # phía viết: thẻ cắt từ memory
python3 memory.py card worlds/sample-wuxia s4-3 --format train-json             # cùng thẻ, dạng JSON
python3 memory.py train-pairs the-rut-tu-van-goc.jsonl --out cap-train.jsonl     # phía train: kiểm thẻ, dựng cặp
```

Luật của khuôn: **chỉ ghi điều mà người đọc lấy được từ chính đoạn văn**. Vì vậy thẻ train không có "muốn gì", "vết
thương", niềm tin, luật thế giới: đoạn văn hiếm khi cho thấy chúng, và nếu lúc train thẻ có mà đoạn văn không có, model
sẽ học cách bịa. Thẻ cảnh đầy đủ (khoảng 100 dòng) vẫn là chỗ bộ kiểm nhìn thế giới; thẻ train (10–20 dòng) là đầu vào
của writer.

| Trường | Bắt buộc | Ví dụ |
|---|---|---|
| `place` `{name, spot?, detail?}` | có | `{"name": "Thiết Kiều Bảo", "spot": "ngục đá dưới bảo"}` |
| `present` `[{name, pronoun?, role?}]` | có | `[{"name": "Đàm Thu Hàn", "pronoun": "hắn"}]`, `pronoun` là chữ người kể dùng gọi người đó |
| `events` `[câu]` | có, tối đa 12 | `["Thạch Tiểu Yên mở khoá rồi nấp vào bóng tối."]` |
| `time`, `pov`, `extras`, `mood`, `value`, `uses`, `known` | không | `pov` phải có trong `present`; `value` có `in`, `out` là `+` hoặc `-` |
| `length` | có trong cặp train | Lấy từ chính đoạn văn (đếm chữ, làm tròn 50), không lấy từ người rút thẻ |

File cho `train-pairs`: mỗi dòng `{"card": {...}, "text": "đoạn văn gốc", "source": "w1 chương 3"}`. Trường lạ, thiếu
trường bắt buộc, `pov` không có mặt thì báo lỗi và bỏ dòng. Tên người trong thẻ mà không thấy trong đoạn văn thì
cảnh báo (rút thẻ có thể đã bịa). Mỗi cặp ra là `{"input": thẻ in ra chữ, "output": đoạn văn, "source": ...}`.

Chưa làm: bước rút thẻ từ đoạn văn (cần frontier model; mỗi lần gọi cần bạn cho phép). Khuôn trên là thứ bước đó phải
điền.

### Bộ đo (`authormem/measure.py`)

```
python3 memory.py measure tac-pham-1.txt tac-pham-2.txt                      # số đo văn phong từng file
python3 memory.py compare bai-viet.txt --author a1.txt a2.txt --other B=b1.txt  # chép, số đo, Delta
```

| Số đo | Cách đếm | Giới hạn |
|---|---|---|
| Độ dài câu, độ dài đoạn | Câu dừng ở `. ! ? …` hoặc xuống dòng; chữ là âm tiết | Không xử lý chữ viết tắt |
| Tỉ lệ lời thoại | Dòng mở bằng gạch ngang là thoại; `" - hắn nói - "` là lời dẫn. Dòng khác: chữ trong ngoặc kép là thoại, cụm ngay trước `: “` là lời dẫn | Kiểu trình bày khác (thoại không dấu) sẽ bị đếm sai |
| Chữ trong lời dẫn | Đếm chữ trong lời dẫn, trừ đại từ ("nói", "hỏi", "rằng") | |
| Đại từ người kể | Đếm thô các chữ có thể là đại từ, ngoài thoại | "bà" trong "bà Hương quản" cũng bị đếm |
| Chép nguyên văn | Chuỗi chung từ N chữ trở lên (mặc định 10) với văn tác giả; in chuỗi dài nhất và chỗ của nó | Ngưỡng 10 là đoán; phải chỉnh theo mức trùng tự nhiên giữa hai cuốn của cùng tác giả |
| Delta | Điểm z của 300 chữ hay gặp nhất, đoạn 5.000 chữ; khoảng cách bài tới từng nhóm, và khoảng "tác giả cách chính mình" (bỏ ra từng đoạn) | Bài dưới 2.000 chữ thì in cảnh báo; chỉ một nhóm thì chưa nói được gần ai hơn |

Mọi số ở đây là mô tả một văn bản, không phải điểm đậu hay rớt. Ngưỡng và khoảng thật chờ kho văn (đặc tả hồ sơ tác
giả, mục 4.3 và 6).

Chạy thử trên văn thật (Hồ Biểu Chánh, Hoàng Ngọc Phách; hết bản quyền): `research/2026-12-12-thu-bo-do-tren-van-that.md`.
Delta đặt đúng mỗi bài về tác giả của nó theo cả hai chiều, và bộ đo chép nguyên văn tìm đúng đoạn được chèn vào. Nhưng
hai tác giả này khác nhau cả ngôi kể lẫn đề tài, nên kết quả chưa nói được gì về hai tác giả cùng thể loại.

## Loại thay đổi

`relation`, `knowledge`, `power`, `injury`, `item`, `faction`, `plant`, `payoff`, `memory`, `time`, `status`,
`question`, `answer`, `look` (đổi ngoại hình), `belief` (đổi niềm tin), `false_belief` (thêm hoặc bỏ một niềm
tin sai), `reveal` (tiết lộ cho người đọc), `development` (đổi trạng thái một mạch dở: `open`, `advanced`, `blocked`),
`clock` (thế lực tiến hoặc lùi trên một mục tiêu), `reputation` (đổi tiếng của nhân vật hay thế lực). Xem các file `journey/stage-NN.json` của thế giới mẫu để biết các trường.

Thêm ở lõi ngày 2026-12-12: `oath`, `hold`, `cost_paid`, `rumour`, `known_as`. Gói trung cổ thêm `title`. Chi tiết ở
mục dưới.

## Các phần thêm khi tách lõi và gói (2026-12-12)

Lý do của từng phần ở `research/2026-12-12-cho-khuon-hong.md` (số dòng ghi trong ngoặc).

| Phần | Ở đâu | Ghi ở đâu | Code làm gì |
|---|---|---|---|
| Sổ lời thề (8) | lõi; kiểu thề là dữ liệu của gói | thay đổi `oath`: `who`, `to` (nhân vật hay thế lực), `kind`, `act` (`swear`, `release`, `break`), `text`; lời thề có từ đầu ở `initial.oaths` | lỗi `OATH` khi kiểu thề không có trong gói, khi giải hay bội một lời thề không có, khi tự thề với mình; thẻ có mục "Lời thề lúc vào cảnh" |
| Làm hại người mình đã thề (9) | lõi | `injury` có `by`, `status` chết có `by`, `relation` có `add_grudge`, `item` có `taken: true` | cảnh báo `OATH_AGAINST` khi người thề làm hại người nhận lời thề mà cảnh không ghi `oath` `act: break`. Chỉ cảnh báo, vì bội thề là cốt truyện |
| Nơi chốn đổi người giữ (10) | lõi | `controlled_by` lúc đầu nhận thế lực hoặc nhân vật; thay đổi `hold` (`place`, `to`) | thẻ in "Thuộc về:" theo người đang giữ lúc vào cảnh |
| Thái ấp (10) | gói trung cổ | `oath` kiểu `fealty` kèm `fief` (mã địa điểm) và `service` (đổi lại phục vụ gì); thái ấp có từ đầu ghi `fief: {"lord", "vassal", "service"}` ở địa điểm | mỗi lúc chỉ thề trung thành với một chúa (lỗi `OATH`); giải hay bội thề thì thái ấp về lại chúa, và nếu người bội thề đang giữ đất thì đất về tay chúa; thẻ in "của ai, ban cho ai, đổi lại gì, đang trong tay ai" |
| Giới hạn số lần dùng (3) | lõi | `uses: {"times": K, "per_days": N}` của sức mạnh | lỗi `USE_LIMIT` khi dùng quá K lần trong N ngày, hoặc khi `uses` ghi sai; thẻ in "còn dùng được x/K lần trong N ngày" |
| Giá đã trả lần này (2, 23) | lõi | `pay_each_use: true` của sức mạnh; thay đổi `cost_paid` (`who`, `skill`, `text`) | lỗi `COST_UNPAID` khi cảnh dùng sức mạnh mà không ghi giá đã trả; thẻ in "trả giá ... lần này"; bảng trạng thái có mục "Giá đã trả" |
| Thước đo giá (C, 2026-12-12) | lõi, tuỳ chọn | `power.meters: [{"id", "name", "unit"}]`; sức mạnh có `cost_meter: {"meter", "per_use"}`; nhân vật có `initial.meters: {mã: số}`; `cost_paid` có thể ghi `amount` thay cho `per_use` | lỗi `METER` khi trả quá số còn lại, khi người trả chưa có mức ban đầu, khi ghi `amount` cho sức mạnh không có thước đo. Thẻ in "tuổi thọ còn 4 năm, mỗi lần mất 1" và "(−1 năm)" ở dòng trả giá; bảng trạng thái có mục "Thước đo giá còn lại". Chưa có cách hồi lại thước đo |
| Phải giữ vật (C, 2026-12-12) | lõi | `weapon` (loại binh khí, so với `weapon_type` của vật), `needs_items` (mã vật, ví dụ thánh tích), `transmission.manuals` (vật cần cho từng bậc) | lỗi `WEAPON`, `NEEDS_ITEM` khi dùng mà không giữ lúc vào cảnh; lỗi `MANUAL` khi lên bậc mà không giữ. Thẻ in "phải giữ: kiếm". Trước đây `WEAPON`, `MANUAL` chỉ chạy ở kiếm hiệp, thánh tích (`magic.needs.relic`) chỉ ở trung cổ; `relic` bỏ, dùng `needs_items` |
| Tầng không bắt buộc (1) | lõi; chữ "tầng" của gói kiếm hiệp | bỏ `levels` thì sức mạnh chỉ có hay không; mô tả việc làm được ở `does` | không cảnh báo `LEVEL_NOTES`; thẻ không in "tầng 1/1" |
| Tên cấm so theo từ trọn (18) | lõi | | "Borsalen" không còn bị chặn vì chứa "Bors"; áp dụng cho cả bộ kiểm và kiểm bài viết |
| Tước đứng trước tên (19) | lõi; dữ liệu của gói hoặc `naming.titles` | | kiểm bài viết không còn coi "Ser Aldwen" là tên lạ |
| Họ, nhà của nhân vật (4) | lõi | `house` của nhân vật | cảnh báo `TRANSMISSION` so `house` với `transmission.family`, không so chữ đầu tên. Gói kiếm hiệp vẫn lấy chữ đầu tên khi nhân vật không ghi `house` |
| Tín điều của thế lực (15) | lõi | `creed` của thế lực (đã có) | thẻ có mục "Tín điều của thế lực" cho các thế lực có mặt qua nhân vật hay qua người giữ nơi chốn |
| Biết mà bị buộc giữ kín (12) | lõi; `confession` của gói trung cổ | `bound: true` (hoặc một câu nói vì sao) trong thay đổi `knowledge`; `bound: false` gỡ ra | cảnh báo `BOUND` khi người bị buộc kể điều ấy cho người khác (`from`); thẻ in "biết (bị buộc giữ kín)" |
| Phép hợp đạo hay tà thuật (16) | gói trung cổ | `magic.standing`: `lawful` hoặc `witchcraft`; thế lực Giáo hội có `church: true` | lỗi `MAGIC` khi thiếu `standing`; lỗi `MAGIC_LIMIT`, `MAGIC_COST` khi phép thiếu `uses`, `cost` hay `pay_each_use`; cảnh báo `WITCHCRAFT_SEEN` khi dùng tà thuật trước mặt người của Giáo hội |
| Nghi thức | gói trung cổ | `magic.needs.rite`; `rites` của thế giới và của cảnh. Thánh tích phải giữ thì ghi `needs_items` của lõi | lỗi `RITE` khi chưa làm nghi thức trong cảnh, hay làm sai loại nơi |
| Ngày có tên (17) | lõi; luật kiêng đánh nhau của gói trung cổ | `calendar.named_days: [{"id", "name", "day", "kind"}]`, `day` là ngày thứ mấy trong năm, tính từ 0 | thẻ in "Hôm nay là: ..."; gói trung cổ cảnh báo `FEAST_FIGHT` khi cảnh có đánh nhau (`fight: true` hoặc `injury` có `by`) trong ngày `kind: "feast"` |
| Tước vị và phong tước (6) | gói trung cổ | `title` của nhân vật; thay đổi `title` (`who`, `to`, `by`); `to: null` là tước bỏ | thẻ và bảng trạng thái in tước; không dính gì tới tầng |
| Danh tính bị che (20) | lõi | `initial.known_as`, thay đổi `known_as` (`who`, `to`); `identity_secret` của nhân vật là bí mật nói tên thật | thẻ in "đang được gọi là ..." và ai có mặt chưa biết tên thật; tên đang dùng được tính là tên của thế giới khi kiểm bài viết |
| Bị yểm có điều kiện giải (21) | lõi (độc có giải dược trong kiếm hiệp cũng dùng được) | `injury` có `add` và `release`; giải bằng `heal` kèm `met` | lỗi `RELEASE` khi `met` không đúng điều kiện đã ghi; thẻ in "chỉ giải được khi: ..." |
| Báo trước bằng lời đồn (7) | lõi | thay đổi `rumour` (`skill`, `text`), hoặc `plant` có `skill` | `FORESHADOW` không cảnh báo nếu người đọc đã nghe đồn về sức mạnh ở cảnh trước |
| Tình yêu cung đình (22) | gói trung cổ (kiểu thề); lõi (vật tin, giữ kín) | `oath` kiểu `love_service`, kèm `token` (mã vật phẩm), `secret: true`, `confidants` | vật tin về tay người thề; cảnh báo `OATH_SEEN` khi lời thề giữ kín được thề trước mặt người ngoài (kể cả người không tên); thẻ in "giữ kín, chỉ ... biết; vật tin: ..." |

Nguồn cho tình yêu cung đình là một trang bài giảng của Đại học DePaul (mức tin thấp hơn luận án), ở
`research/2026-12-12-nguon-trung-co.md`, mục 3b.

## Các phần thêm từ nghiên cứu (2026-12-12)

Lý do và nguồn của từng phần ở `research/2026-12-12-de-xuat-thay-doi.md`.

| Phần | Ghi ở đâu | Code làm gì |
|---|---|---|
| Niềm tin sai của nhân vật | thay đổi `false_belief` (`holds`, `about`, `how`) | giữ trong trạng thái; tự bỏ khi nhân vật biết sự thật về bí mật `about`; thẻ in "tin sai" |
| Cách biết | `how` (`saw`, `told`, `inferred`, `overheard`) và `from` trong thay đổi `knowledge` | kiểm giá trị; thẻ in "biết (nghe kể từ X)" |
| Người đọc là một người biết | tự động: người đọc biết điều nhân vật điểm nhìn biết; thêm bằng `reveal` | thẻ có mục "Người đọc biết gì": điều người đọc chưa biết thì lời kể không được nói thẳng; điều người đọc biết mà nhân vật chưa biết thì giữ khoảng cách |
| Cảnh xoay một giá trị | `value` của cảnh: `name`, `in`, `out` (`+` hoặc `-`) | lỗi khi dấu sai; cảnh báo khi thiếu hoặc khi dấu không đổi |
| Giới hạn, điểm yếu, nguồn sức, thời lượng | `limits`, `weakness`, `source`, `duration` của sức mạnh | thẻ in cạnh tên sức mạnh; cảnh báo khi thiếu |
| Truyền thừa | `transmission`: `by` (mỗi gói có danh sách riêng, xem bảng ở mục "Lõi và gói thể loại"), `family`, `manuals` (bí kíp cần cho từng tầng, kiếm hiệp), `restricted`, `deviation` | lỗi khi lên tầng mà không giữ bí kíp (kiếm hiệp); cảnh báo khi người học sai phái hoặc sai họ |
| Thứ tự kể | chương cho thứ tự kể, chặng cho thứ tự xảy ra; cảnh kể lệch ghi `told_as`: `flashback`, `flashforward` | lỗi khi kể lệch mà không ghi, hoặc ghi mà không lệch; trạng thái nhân vật tính theo lúc xảy ra, hiểu biết của người đọc tính theo thứ tự kể; cảnh trước và sau trên thẻ là theo thứ tự kể |
| Sổ mạch dở | tuyến, chi tiết gieo, câu hỏi gộp một sổ; `thread_resolves` của cảnh khép tuyến | thẻ có mục "Mạch đang dở"; cảnh báo hết truyện mà tuyến chưa khép |
| Mục tiêu của thế lực | `goals` của thế lực (`text`, `steps`, `start`), thay đổi `clock` | lỗi khi vượt số bước hoặc xuống dưới 0; thẻ in tiến độ (bằng chứng yếu, chỉ có từ blog: dùng hay bỏ tuỳ bạn) |
| Danh tiếng và bản chất | `standing`: `reputation` và `truth` của thế lực, nhân vật | thẻ in "tiếng" (kiếm hiệp: "trên giang hồ"; trung cổ: "trong xứ") cạnh "thực ra" |
| Báo trước | `decisive: true` trong `uses_skills` | cảnh báo khi sức mạnh quyết định một cảnh mà người đọc chưa thấy nó dùng, hay nghe đồn về nó, ở cảnh nào trước |
| Lọc theo điểm nhìn, ngân sách | tự động; `--budget N` | thẻ ghi rõ ý nghĩ của người không phải điểm nhìn chỉ được lộ qua lời nói, hành động; gợi tả cảnh qua tâm trạng điểm nhìn; ngân sách bỏ mục ít quan trọng trước, không bao giờ bỏ mục cốt lõi |
| Tra lịch sử | lệnh `history` | trả lời "điều này đúng từ cảnh nào đến cảnh nào" |
| Truy nguồn | `source` (`work`, `where`, `quote`) trên bất kỳ mục nào | lệnh `parts` đếm số mục có nguồn; chờ kho văn |
| Ân oán hai chiều | `add_grudge` (`text`, `for`: `self`, `family`, `friend`, `justice`, cộng giá trị của gói) và `settle_grudge` bên cạnh `add_debt`, `settle_debt` | lỗi khi trả mối thù không có hoặc thiếu "báo cho ai"; ma trận và thẻ in "nợ ân" và "mang thù" |

## Bộ kiểm

Lỗi (chặn việc cắt thẻ): mã không tồn tại, tên cấm, trùng tên, quá 5 nhân vật trong cảnh, điểm nhìn không hợp lệ,
người chết có mặt, đi đường nhanh hơn bản đồ cho phép, dùng võ công chưa học, dùng vật không giữ, hành động theo bí
mật chưa biết, gợi lại ký ức chưa có, trả chi tiết chưa gieo, hiểu biết đi lùi, vượt số tầng của võ công, thiếu giới
tính, chỗ cụ thể không nằm trong địa điểm của cảnh, dùng võ công cần binh khí mà không giữ binh khí đó, bí mật xuất hiện trước cảnh nó xảy ra (`from_scene`), chương không
phủ đủ mọi cảnh theo thứ tự, cảnh không thuộc tuyến nào, lên tầng tâm pháp mà không giữ bí kíp, dấu giá trị sai,
trả mối thù không có, bỏ niềm tin sai không có, cách biết không hợp lệ.
Thêm ngày 2026-12-12 ở lõi: thể loại không có (`GENRE`), lời thề sai (`OATH`), dùng quá số lần (`USE_LIMIT`), dùng
mà không ghi giá đã trả (`COST_UNPAID`), giải bùa không đúng điều kiện (`RELEASE`). Ở gói trung cổ: thề trung thành với
hai chúa cùng lúc và thái ấp kèm lời thề không phải chư hầu (`OATH`), mang thù cho chúa mà chưa thề với ai (`GRUDGE`),
phép thiếu giới hạn, giá hay `standing` (`MAGIC_LIMIT`, `MAGIC_COST`, `MAGIC`), thiếu nghi thức (`RITE`).
Thêm sau (việc C): trả giá quá thước đo (`METER`), dùng mà không giữ vật cần (`NEEDS_ITEM`); `WEAPON`, `MANUAL` nay chạy cho mọi thể loại.

Cảnh báo: nhân vật thiếu "muốn gì", thử thách chặng sau nhẹ hơn chặng trước, chi tiết gieo 3 chặng chưa trả, thiếu một
trong sáu khối nền, thẻ nhân vật quá dài, người thay đổi mà không có mặt, tầng võ công chưa mô tả làm được gì, nhân
vật chưa có đại từ người kể dùng, thiếu ngoại hình, nhân vật điểm nhìn thiếu niềm tin lúc đầu, cảnh thiếu tâm trạng
nhân vật điểm nhìn, tuyến truyện bỏ ngỏ 3 chặng, hết truyện (`"complete": true`) mà niềm tin chưa tới điểm cuối, cảnh thiếu giá trị xoay hoặc giá trị không đổi dấu,
võ công thiếu giới hạn, điểm yếu hay truyền thừa, người học không hợp cách truyền, và khi hết truyện: câu hỏi chưa
trả lời, nhân vật vẫn tin sai, người đọc chưa được biết điều nhân vật đã biết.
Thêm ngày 2026-12-12 ở lõi: chưa chọn thể loại (`GENRE`), làm hại người mình đã thề mà không ghi bội thề
(`OATH_AGAINST`), thề giữ kín trước mặt người ngoài (`OATH_SEEN`), người bị buộc giữ kín kể ra (`BOUND`), cách truyền
không có trong gói (`TRANSMISSION`). Ở gói trung cổ: dùng tà thuật trước người của Giáo hội (`WITCHCRAFT_SEEN`), đánh
nhau trong ngày lễ (`FEAST_FIGHT`). `LEVEL_NOTES` chỉ chạy cho sức mạnh có `levels`.

Kiểm bài viết: tên cấm (so theo từ trọn), tên của thế giới nhưng không có trong thẻ (lỗi); cụm viết hoa lạ (bỏ qua
tước đứng trước tên), lặp chuỗi 8 tiếng, lời kể dùng "tôi" ngoài lời thoại (cảnh báo).

## Giới hạn

- Luật cứng của thế giới là câu chữ, code không kiểm được; chúng chỉ được in vào thẻ.
- Các phép kiểm "dùng võ công", "hành động theo bí mật" chỉ chạy trên những gì cảnh khai báo (`uses_skills`,
  `acts_on_secrets`), không đọc hiểu câu văn của sự kiện.
- Kiểm tên trong bài viết bỏ qua tên một tiếng, và không biết bài viết có thêm chi tiết ngoài thẻ hay không.
- Thế giới mẫu do máy viết để thử khuôn; khuôn đặt tên, lối kể và danh sách tên cấm là tạm. Chưa có kho văn
  (2026-12-12), nên phần rút khuôn từ tác giả để sau.
- Chưa có: bước chọn giữa nhiều bản nháp, bước rút khuôn từ tác giả, bước sinh thế giới đầy đủ.
- Không làm từ bảng đề xuất: nhánh giả định (bằng chứng yếu) và thứ bậc cao thủ (không có nguồn học thuật; chờ kiểm
  trên tác phẩm của tác giả). Chức vị trong phái và minh chủ võ lâm cũng chờ kho văn.
- Ngân sách độ dài bỏ cả khối theo thứ tự ưu tiên do tôi đặt, chưa đo với writer nào.
- Thẻ cảnh dài khoảng 100 dòng ở cảnh đông người; chưa thử với writer nào nên chưa biết phần nào thừa.
- Thế giới mẫu không có cảnh hồi tưởng; phần này chỉ được thử trên bản sao trong test.
- Gói thể loại (2026-12-12):
  - Kiểm bài viết bắt "tôi" và đếm lặp theo tiếng: đó là luật của tiếng Việt, không phải của thể loại. Truyện viết bằng
    ngôn ngữ khác sẽ cần một "gói ngôn ngữ"; chưa làm.
  - Tên cấm chỉ còn ở `rules.json` của từng thế giới (đã quyết 2026-12-12). Thế giới mới phải tự chép danh sách vào;
    không có danh sách mặc định nữa.
  - `OATH_AGAINST` chỉ thấy các việc làm hại có ghi người làm (`by`, `add_grudge`, `taken`). Một nhát kiếm ghi
    `injury` mà không có `by` thì không bị bắt.
  - `RELEASE` so điều kiện giải bằng nguyên văn: `met` phải chép đúng câu `release`. Code không hiểu nghĩa câu.
  - Mỗi lần dùng phải ghi `cost_paid`, nhưng code không kiểm câu trong `cost_paid` có khớp với `cost` của sức mạnh
    không; người duyệt phải đọc.
  - `WITCHCRAFT_SEEN` chỉ xét người có mặt thuộc thế lực có `church: true`; không biết ai "nhìn thấy" theo câu văn.
  - Lễ thề chư hầu, thái ấp, ấn tín xưng tội dựa trên hiểu biết chung, chưa có nguồn (xem
    `research/2026-12-12-nguon-trung-co.md`, mục 3). Tình yêu cung đình dựa trên một trang bài giảng, không phải bài
    đã thẩm định.
  - Gói trung cổ chưa có chiến tranh, vây thành, toà án Giáo hội.
  - `sample-medieval` chưa duyệt, chưa kết, chưa có cảnh danh tính bị che, bị yểm hay tình yêu cung đình; ba phần đó
    chỉ được thử trên bản sao trong test.
  - Bản sao lưu code trước khi gộp ở `.backup-pre-split-2026-12-12/`.
- Người đọc chỉ tự biết theo nhân vật điểm nhìn; điều người đọc thấy mà nhân vật điểm nhìn không biết phải ghi tay
  bằng `reveal`, và code không đọc câu văn để kiểm lời kể có lỡ tiết lộ hay không.


## Train writer trên Colab G4 (thêm 2026-12-13)
- **Notebook:** `colab/train_writer_g4.ipynb`, sinh ra từ `colab/make_notebook.py`. Hướng dẫn tiếng Việt từng bước: `colab/HUONG-DAN-G4.md`.
- **Dữ liệu diễn tập (Morris):** `scripts/make_rehearsal.py` tạo thư mục `data/rehearsal-morris/`.
- **Chấm trên máy:** `scripts/score_rehearsal.py` đo Delta và tỉ lệ chép nguyên văn, đồng thời tạo bộ đọc mù.
- **Thẻ tiếng Anh:** dùng `--lang en` cho `card --format train`, `train-pairs`, `measure` và `compare`. Lúc train và lúc viết phải dùng cùng một bộ nhãn.
- **Rút thẻ từ văn:** hướng dẫn ở `prompts/rut-the-train.md`. Lệnh `memory.py assemble` cắt đoạn văn tại chỗ chuyển cảnh.

- **Chuẩn bị trước khi train:** danh sách việc và tình trạng ở `research/2026-12-13-chuan-bi-truoc-train.md`.
  - `memory.py prep-corpus`: làm sạch sách nguyên cuốn và cắt thành các đoạn liền nhau, mỗi đoạn có trường `before`.
  - `scripts/review_sheet.py`: tạo tờ duyệt thẻ cho người đọc.
  - `scripts/judge.py` cùng `prompts/cham-bam-the.md`: giám khảo "bám thẻ".

# Chỗ khuôn hỏng hoặc đọc sai khi viết truyện trung cổ pha phép hiếm (2026-12-12)

Đi kèm:
- `research/2026-12-12-kiem-ke-khuon.md`: từng trường thuộc nhóm nào.
- `research/2026-12-12-nguon-trung-co.md`: nguồn về thể loại.
- Thế giới mẫu `worlds/sample-medieval/`: 3 chặng, 4 cảnh, 3 chương, 2 tuyến, 5 nhân vật. Chưa mục nào được đánh dấu duyệt; chỉ bạn duyệt.

Tôi không sửa code. Mọi bằng chứng dưới đây lấy từ việc chạy lệnh trên thế giới mẫu. Có 7 "phép thử" chạy trên **bản sao** của thế giới mẫu trong thư mục tạm, để xem khuôn phản ứng thế nào khi ghi đúng ý trung cổ. Thế giới mẫu thật không chứa các phép thử ấy.

## 1. Kết quả chạy trên thế giới mẫu (nguyên văn)

`python3 memory.py check worlds/sample-medieval`:

```
CẢNH BÁO [TRANSMISSION] c_merrow: Merrow Lisk học Phép Giữ Hơi (gia truyền họ Lisk) mà không mang họ ấy
CẢNH BÁO [FORESHADOW] s3-1: k_giuhoi quyết định cảnh này mà người đọc chưa thấy nó dùng ở cảnh nào trước
0 lỗi, 2 cảnh báo
```

- **TRANSMISSION là báo nhầm.** Merrow Lisk *có* mang họ Lisk, nhưng tên kiểu Tây đặt họ ở sau. Code kiểm bằng `ch["name"].startswith(tr["family"])` (`checks.py` 122), tức là giả định họ đứng đầu như "Khuất Bá Lâm".
- **FORESHADOW là cảnh báo đúng.** Phép hiếm lần đầu xuất hiện đã quyết định cảnh. Tôi để nguyên để thấy cách khuôn xử lý. Nhưng xem dòng 7 trong bảng: trong truyện, lời đồn về phép cũng là một cách báo trước, mà code không tính.

`python3 memory.py parts worlds/sample-medieval`: không lỗi. Số mục: 5 nhân vật, 4 cảnh, 3 "võ công", 1 niềm tin sai, 1 lần tiết lộ cho người đọc, 3 ân oán (2 món nợ, 1 mối thù), 1 mục tiêu thế lực. Phần "Truyền thừa ... bí kíp phải cầm; người học sai phái hay sai họ thì cảnh báo" vẫn đếm phép của Merrow là một "võ công".

`python3 memory.py card worlds/sample-medieval s3-1 --allow-draft` cắt được thẻ. Không có `--allow-draft` thì từ chối, đúng như thiết kế:

```
KHÔNG CẮT THẺ: Thẻ chỉ lấy mục đã duyệt. Chưa duyệt: bí mật s_thuocdoc, cảnh s3-1, nhân vật Aldwen Corrow, nhân vật Merrow Lisk, võ công Kiếm khiên kỵ sĩ, võ công Phép Giữ Hơi, địa điểm Rừng Gai Đen
```

Những dòng trên thẻ đọc sai (nguyên văn):

```
- Merrow Lisk: Phép Giữ Hơi tầng 1/1 (giữ hơi thở của một người sắp chết qua một đêm, ...)
- Aldwen Corrow: Kiếm khiên kỵ sĩ tầng 2/3 (hiệp sĩ mới phong: ...)
- Aldwen Corrow: tiếng trên giang hồ: hiệp sĩ đã lấy lại Hollin một mình; thực ra: ...
- Nhà Dunmere: tiếng trên giang hồ: lãnh chúa sùng đạo, công bằng với chư hầu; ...
```

Thẻ s1-2, của linh mục: `- Cha Tamsel: chưa có võ công đáng kể`. Thẻ s2-1: `- Tiếng của Aldwen Corrow trên giang hồ từ đây: hiệp sĩ đã lấy lại Hollin một mình`.

Kiểm bài viết trên một đoạn thử cho s1-1 ("...khi Ser Aldwen quỳ xuống trước Haverel Dunmere..."):

```
CẢNH BÁO [NAME_UNKNOWN] s1-1: cụm viết hoa không có trong memory, có thể là tên tự bịa: Ser Aldwen
```

### Bảy phép thử trên bản sao (nguyên văn, chỉ phần mới)

| Phép thử | Ghi thêm vào bản sao | Kết quả |
|---|---|---|
| P1 | Mối thù báo cho chúa công: `"for": "lord"` | `LỖI [GRUDGE] s2-1: mối thù phải ghi báo cho ai (self, family, school, friend, justice): {'text': 'cướp Hollin của chúa công', 'for': 'lord'}` |
| P2 | Loại thay đổi `oath` (lễ thề) và `fief` (trao thái ấp) | `LỖI [CHANGE] s1-1: loại thay đổi không hợp lệ: oath` và `LỖI [CHANGE] s1-1: loại thay đổi không hợp lệ: fief` |
| P3 | Cha Tamsel kể cho Aldwen điều nghe khi xưng tội (phá ấn tín) | Không có lỗi nào về việc phá ấn tín. Chỉ có lỗi dây chuyền ở cảnh sau: `LỖI [KNOW_DOWN] s2-1: c_aldwen đang 'biết' không thể lùi về 'nghi'` |
| P4 | Cách biết `how: "confession"` | `LỖI [CHANGE] s1-2: cách biết không hợp lệ: confession (saw, told, inferred, overheard)` |
| P5 | Đổi tên Varric thành "Borsalen Holt" (tên tự đặt, chỉ chứa chuỗi "Bors") | `LỖI [NAME_BANNED] c_varric: tên 'Borsalen Holt' trùng tên cấm 'Bors'` |
| P6 | Merrow dùng Phép Giữ Hơi lần hai ngay đêm sau (luật: mỗi tuần trăng một lần) | `0 lỗi, 2 cảnh báo`: không bắt được |
| P7 | Aldwen đâm chính lãnh chúa mình vừa thề trung thành | `0 lỗi, 2 cảnh báo`: không bắt được |

## 2. Bảng chỗ hỏng

> **Cập nhật 2026-12-12:** bạn đã duyệt cách chia ở mục 3 kèm bốn quyết định (sổ lời thề vào lõi; giới hạn số lần dùng và giá đã trả vào lõi; tầng ở lõi nhưng không bắt buộc; làm thêm các dòng 4, 6, 7, 12, 15–22). Cột cuối ghi dòng nào đã làm trong code. Chi tiết ở `README.md`, mục "Các phần thêm khi tách lõi và gói".

Cột "Cắt về đâu":
- **lõi:** mọi thể loại.
- **gói KH:** chỉ kiếm hiệp.
- **gói TC:** chỉ trung cổ.

Cột "Loại": trường, phép kiểm, loại thay đổi, hay chữ.

| # | Cái gì hỏng | Bằng chứng | Cắt về đâu | Loại | Đã làm (2026-12-12) |
|---|---|---|---|---|---|
| 1 | **Phép bị ép vào "võ công có tầng".** Phép Giữ Hơi không có tầng; phải ghi `levels: 1` và `level_notes."1"` để khỏi bị cảnh báo LEVEL_NOTES | Thẻ: "Phép Giữ Hơi tầng 1/1"; `power.json` của mẫu | Lõi: khối "sức mạnh" có tên, giá, giới hạn, điểm yếu, nguồn, thời lượng, binh khí. Gói KH: `levels`, `level_notes`, `manuals`. Gói TC: loại phép, số lần dùng | trường + chữ | Đã làm: lõi, `levels` không bắt buộc; chữ "tầng" của gói KH |
| 2 | **Giá của phép không thành trạng thái.** "Mất một năm tuổi thọ mỗi lần" chỉ là chữ tĩnh trong `cost`. Muốn ghi việc đã trả, tôi phải dùng `look` (lọn tóc bạc) cộng `reveal` | `stage-03.json`, cảnh s3-1, e1; bảng trạng thái không có dòng nào về tuổi thọ của Merrow | Lõi: một loại thay đổi "trả giá" ghi vào sổ của người dùng (ví dụ: tuổi thọ còn lại, cảm giác ở tay trong kiếm hiệp). Gói TC định nghĩa giá cụ thể | loại thay đổi | Đã làm: lõi, `pay_each_use` + thay đổi `cost_paid`. Không làm con số tuổi thọ (câu hỏi 2 chưa quyết) |
| 3 | **Giới hạn số lần dùng không kiểm được** | P6: dùng hai đêm liền, `0 lỗi` | Lõi: trường "mỗi N ngày dùng được K lần" và phép kiểm khi `uses_skills` vượt mức. Kiếm hiệp cũng cần: "vận nửa canh giờ rồi phải điều tức" | trường + phép kiểm | Đã làm: lõi, `uses: {times, per_days}`, lỗi `USE_LIMIT` |
| 4 | **Truyền theo họ giả định họ đứng đầu tên** | Cảnh báo TRANSMISSION ở mục 1 | Lõi: nhân vật có trường `family` (họ, nhà) riêng; phép kiểm so trường ấy, không so đầu tên | trường + phép kiểm | Đã làm: lõi, `house`; gói KH lấy chữ đầu tên khi thiếu |
| 5 | **Cách truyền chỉ có sư truyền, gia truyền, bí kíp.** Hiệp sĩ học qua bảy năm làm cận vệ; phù thủy học từ mẹ, không có sách. Tôi phải ghi `by: "master"` cho kiếm của hiệp sĩ chỉ để khỏi bị SKILL_SHAPE ("chưa có truyền thừa") | `power.json`; `checks.py` 265–269 đòi `transmission` cho mọi sức mạnh | Gói KH giữ `master/family/manual`. Gói TC: `squire` (làm cận vệ), `family`, `church` (được Giáo hội truyền). SKILL_SHAPE ở lõi chỉ nên đòi giới hạn và điểm yếu | trường + phép kiểm + chữ | Đã làm: gói TC `master`, `squire`, `family`, `church`; SKILL_SHAPE lõi chỉ đòi giới hạn, điểm yếu |
| 6 | **Cấp bậc hiệp sĩ không phải tầng sức mạnh.** Cận vệ → hiệp sĩ → lãnh chúa là tước, do người khác phong, có lễ, có thể bị tước | Thẻ: "Kiếm khiên kỵ sĩ tầng 2/3 (hiệp sĩ mới phong...)": tước bị nhét vào tầng | Gói TC: trường tước vị của nhân vật, loại thay đổi "phong tước" hay "tước tước". Nguồn không xếp võ nghệ hiệp sĩ theo tầng | trường + loại thay đổi | Đã làm: gói TC, `title` + thay đổi `title` |
| 7 | **Báo trước chỉ tính lần dùng, không tính lời đồn.** Phép hiếm thường được báo trước bằng lời đồn ("bà lang trong rừng biết giữ hơi người chết") chứ không bằng một lần dùng | Cảnh báo FORESHADOW ở mục 1; `checks.py` 270–275 chỉ xem `uses_skills` | Lõi: chấp nhận báo trước bằng `plant` hay `reveal` gắn với sức mạnh ấy | phép kiểm | Đã làm: lõi, `rumour` hoặc `plant` có `skill` |
| 8 | **Không có sổ lời thề.** Lễ thề chư hầu phải ghi thành chữ trong `relation.set.type`: "chư hầu đã thề trung thành (...)". Không có điều khoản, không có trạng thái giữ hay phá | P2: `loại thay đổi không hợp lệ: oath`; `stage-01.json`, cảnh s1-1, e1 | Lõi: loại thay đổi `oath` (ai, với ai, thề gì, giữ/phá). Kiếm hiệp cũng có thề độc và kết nghĩa. Gói TC: kiểu thề (trung thành chư hầu, lời nguyện, lời hứa với quý bà) | loại thay đổi | Đã làm: lõi, thay đổi `oath`; kiểu thề do gói |
| 9 | **Phá lời thề không bị bắt** | P7: chư hầu đâm chủ, `0 lỗi` | Lõi: cảnh báo khi một thay đổi (`injury`, `add_grudge`, `item` lấy đi) đi ngược một lời thề còn hiệu lực mà không kèm ghi "phá thề". Chỉ cảnh báo, vì phá thề là cốt truyện | phép kiểm | Đã làm: lõi, cảnh báo `OATH_AGAINST` |
| 10 | **Thái ấp không đổi chủ được.** `controlled_by` cố định từ đầu truyện và chỉ nhận thế lực, không nhận nhân vật. Aldwen lấy lại Hollin, nhưng thẻ vẫn tin Hollin của Nhà Holt. Hiến chương phải làm thành vật phẩm, mà cầm hiến chương không có nghĩa là giữ đất | P2: `loại thay đổi không hợp lệ: fief`; thẻ s2-1: "Thuộc về: Nhà Holt"; `items.json` (`i_hienchuong`) | Lõi: loại thay đổi "đổi người giữ nơi chốn" (nhận cả nhân vật). Gói TC: thái ấp giữ "từ ai" và "đổi lại phục vụ gì" | loại thay đổi + trường | Đã làm: lõi `hold`; gói TC `fief` (ban từ ai, đổi lại gì) |
| 11 | **"Báo cho ai" không có chủ quân, nhà, Giáo hội.** `school` nghĩa là "sư môn" | P1: lỗi GRUDGE; `base.py` 11 | Lõi: danh sách chung (`self`, `family`, `friend`, `justice`), và mỗi gói thêm giá trị của mình (KH: `school`; TC: `lord`, `house`, `church`) | trường + chữ | Đã làm: gói KH `school`; gói TC `lord`, `house`, `church` |
| 12 | **Không ghi được "biết qua xưng tội" và "biết mà không được nói".** Ấn tín phải ghi bằng `how: "told"` cộng `obstacle` là chữ. Phá ấn tín không bị bắt | P4: lỗi CHANGE; P3: không lỗi riêng; `stage-01.json`, cảnh s1-2 | Lõi: cờ "bị buộc giữ kín" trên hiểu biết (kiếm hiệp cũng có lời thề giữ bí mật môn phái), kèm cảnh báo khi người bị buộc truyền điều ấy cho người khác. Gói TC thêm cách biết `confession` | trường + phép kiểm | Đã làm: lõi `bound`, cảnh báo `BOUND`; gói TC `confession` |
| 13 | **"Tiếng trên giang hồ"** | Thẻ s3-1, s2-1 (mục 1); `card.py` 79, 442; `report.py` 72 | Lõi: "danh tiếng". Mỗi gói đặt chữ riêng (KH: "trên giang hồ"; TC: "trong vùng", "ở triều đình") | chữ | Đã làm (bản cắt thử): chữ của gói |
| 14 | **"Võ công" ở mọi nhãn**, cả với linh mục và phù thủy | "Cha Tamsel: chưa có võ công đáng kể"; lời từ chối "võ công Phép Giữ Hơi"; SKILL_SHAPE "võ công chưa có"; phần "Võ công" trong `parts` | Lõi: "sức mạnh". Gói đặt chữ riêng | chữ | Đã làm (bản cắt thử): chữ của gói |
| 15 | **Giáo lý không lên thẻ.** Chỗ tự nhiên để ghi "phép ngoài Giáo hội là tà thuật" là `creed` của thế lực, nhưng `creed` không bao giờ được in | Thẻ s3-1 không có dòng nào về giáo lý; `grep creed authormem/*.py` không có kết quả | Lõi: in `creed` của các thế lực có mặt trong cảnh (qua nhân vật hay qua nơi chốn) | thẻ (trường đã có) | Đã làm: lõi, mục "Tín điều của thế lực" trên thẻ |
| 16 | **Phép là tội, bị thấy là bị xét, nhưng khuôn không biết ai đã thấy phép được dùng** | `stage-03.json`, s3-1: chỉ có `obstacle` bằng chữ ("Giáo hội coi bà là phù thủy") | Gói TC: sức mạnh có trường "bị coi là" (hợp đạo / tà thuật). Cảnh báo khi dùng phép tà trước mặt người của Giáo hội mà không ghi hậu quả. Nguồn: Goodison, "illicit, learned magic as usurpations of power" | trường + phép kiểm | Đã làm: gói TC, `magic.standing`, cảnh báo `WITCHCRAFT_SEEN` |
| 17 | **Lịch không có ngày lễ.** "Kiêng đánh nhau trong ngày lễ thánh" chỉ là chữ trong `society` | `society.json`; lịch chỉ có `days_per_year` và `seasons` (`loader.py` 85–90) | Lõi: lịch có "ngày có tên" (lễ, giỗ; kiếm hiệp có ngày giỗ thầy). Gói TC: luật cấm đánh nhau trong ngày lễ, thành cảnh báo | trường + phép kiểm | Đã làm: lõi `named_days`; gói TC cảnh báo `FEAST_FIGHT` |
| 18 | **Tên cấm so theo chuỗi con.** Tên cấm ngắn (Bors, Kay, Lot) chặn cả tên tự đặt vô hại | P5: "Borsalen Holt" bị chặn; `checks.py` 138, `draft.py` 52 | Lõi: so theo từ trọn vẹn | phép kiểm | Đã làm: lõi, so theo từ trọn |
| 19 | **Tước đứng trước tên bị coi là tên lạ.** "Ser Aldwen", "Lãnh chúa Haverel" là cách gọi bình thường | Kiểm bài viết: NAME_UNKNOWN "Ser Aldwen" | Lõi: danh sách tước hay danh xưng được phép đứng trước tên. Gói TC cho dữ liệu (Ser, Cha, Lãnh chúa) | trường + phép kiểm | Đã làm: lõi; dữ liệu `TITLES` của gói TC |
| 20 | **Không có danh tính bị che (giấu tên, cải trang).** Quy ước phổ biến của romance ("Fair Unknown") | Nguồn: McKinstry "disguises and incognito"; Goodison về Libeaus. Thế giới mẫu không có cảnh này | Lõi: nhân vật có "tên đang được gọi" khác tên thật; ai biết tên thật thì đi qua `secrets`. Kiếm hiệp cũng dùng | trường | Đã làm: lõi, `known_as`, `identity_secret` |
| 21 | **Bị yểm có điều kiện giải** | Nguồn: Goodison, "The enchantment stipulates its means of release". Thế giới mẫu không có; nếu có, chỉ ép được vào `injury` | Gói TC (có thể lõi): trạng thái kèm điều kiện giải; `heal` phải nêu điều kiện đã thoả | trường + loại thay đổi | Đã làm: lõi, `injury` có `release`, giải phải có `met` |
| 22 | **Tình yêu cung đình không có chỗ** (phục vụ quý bà, vật tin, giữ kín) | Nguồn chỉ có một câu (Goodison, "knightly chivalry against courtly love"). Thế giới mẫu không có nhân vật quý bà | Gói TC, **để sau**: cần nguồn tốt hơn trước khi thiết kế | trường | Đã làm, bản tối thiểu: kiểu thề `love_service`, `token`, `secret`, `confidants`; nguồn ở `nguon-trung-co.md` mục 3b |
| 23 | **Người làm phép không phải điểm nhìn thì thẻ vẫn ổn, nhưng "cái giá" chỉ hiện một lần cho mỗi sức mạnh** (`card.py` 327–338). Nếu giá được trả trong cảnh này, thẻ không nói rõ "giá đã trả lần này" | Thẻ s3-1: "cái giá: Người làm phép mất một năm tuổi thọ mỗi lần dùng" là luật, không phải sự kiện | Đi cùng dòng 2 | chữ (thẻ) | Đã làm: thẻ in "trả giá ... lần này" |

### Những gì khuôn hiện tại làm được tốt cho trung cổ (không phải sửa)

- **Cấu trúc phiêu lưu theo chặng:** `trial`, `stakes`, `realised`, đường đi có số ngày. Hợp với nguồn ("Memory is mapped onto literal journeys, places").
- **Ma trận bí mật với cột người đọc.** Thẻ s3-1 viết đúng: "Người đọc đã biết mà Aldwen Corrow, Merrow Lisk chưa biết: Lãnh chúa Haverel Dunmere đã trả tiền ...". Thẻ cũng chặn đúng: Aldwen chỉ "nghi" nên vẫn được hành động (`acts_on_secrets`).
- **Niềm tin sai, giá trị xoay, chương, tuyến, mạch dở, nợ ân, mối thù, đồng hồ thế lực, danh tiếng và bản chất.** Tất cả dùng được nguyên. Chỉ phải đổi chữ (dòng 11, 13).
- **Đền tội có thể ghi như một món nợ** (`add_debt`), không cần loại mới. Tôi chưa dùng trong mẫu.
- **`status` nhận chữ bất kỳ,** nên "bị rút phép thông công", "bị đặt ngoài vòng pháp luật" in được lên thẻ. Code chỉ hiểu `dead`.

### Chỗ tôi đã ép trong thế giới mẫu (để không ai tưởng đó là thiết kế)

> **Cập nhật 2026-12-12:** các chỗ ép dưới đây đã được thay bằng cấu trúc riêng trong `worlds/sample-medieval` (xem `README.md`). Riêng `"complete": false` không phải chỗ ép mà là thật: truyện mẫu chưa kết. Lọn tóc bạc (`look`) và `reveal` vẫn giữ, vì đó là điều người đọc thấy, không còn là cách ghi giá; giá đã trả nay ghi bằng `cost_paid`.

| Chỗ | Ép thế nào |
|---|---|
| Phép Giữ Hơi | `levels: 1`, `level_notes."1"`, `transmission.by: "family"` |
| Kiếm của hiệp sĩ | tầng 1/2/3 = cận vệ / hiệp sĩ mới phong / lão luyện; `transmission.by: "master"` |
| Lễ thề | chữ trong `relation.set.type` |
| Hollin đổi chủ | không ghi được; `controlled_by` vẫn là `f_holt` |
| Ấn tín xưng tội | `how: "told"`, cộng `obstacle` bằng chữ, cộng luật cứng `h3` (chỉ in, không kiểm) |
| Giá của phép đã trả | `look` (lọn tóc bạc) cộng `reveal` |
| Truyện chưa kết | `"complete": false`, nên các cảnh báo cuối truyện không chạy |

## 3. Đề xuất chia lõi và gói thể loại

Đây là đề xuất để bạn xem, chưa ai duyệt. Tôi không đụng tới `split-draft/`, nơi một agent khác đang làm.

**Lõi (mọi thể loại):**
- Nơi chốn, đường đi, thời gian; lịch có ngày có tên.
- Nhân vật: muốn, vết thương, giọng, ngoại hình, cung phát triển, đại từ; thêm `family` và "tên đang được gọi".
- Bí mật, ma trận hiểu biết, người đọc, niềm tin sai; thêm cờ "bị buộc giữ kín".
- Giá trị xoay, chương, tuyến, mạch dở, gieo và trả, câu hỏi.
- Quan hệ: nợ, thù, với danh sách "báo cho ai" mở rộng được.
- **Sổ lời thề** (mới), kèm cảnh báo phá thề.
- Thế lực, mục tiêu, đồng hồ, danh tiếng và bản chất; in `creed`.
- **Nơi chốn đổi chủ** (mới).
- **Khối "sức mạnh" chung:** tên, giá, giới hạn, điểm yếu, nguồn, thời lượng, binh khí, số lần dùng mỗi khoảng thời gian, báo trước. Thêm loại thay đổi "trả giá".
- Mọi nhãn chữ lấy từ gói. Lõi chỉ có chữ trung tính ("sức mạnh", "danh tiếng").
- Tên cấm so theo từ trọn; danh xưng được phép đứng trước tên.

**Gói kiếm hiệp:** tầng và mô tả tầng; truyền thừa `master/family/manual`; bí kíp từng tầng; phái giữ môn võ; luyện sai (`deviation`); "báo cho" `school`; chữ "võ công", "tầng", "giang hồ", "sư môn"; các phép kiểm LEVEL, MANUAL, TRANSMISSION, LEVEL_NOTES.

**Gói trung cổ:**
- Tước vị và phong tước.
- Kiểu lời thề (chư hầu, lời nguyện, lời hứa với quý bà).
- Thái ấp "giữ từ ai, đổi lại gì".
- Cách biết `confession`.
- "Báo cho" `lord`, `house`, `church`.
- Nguồn của phép (tự nhiên, hắc thuật, ơn trên, tiên) và "bị coi là" (hợp đạo hay tà thuật), cảnh báo khi dùng phép tà trước người của Giáo hội.
- Trạng thái bị yểm có điều kiện giải.
- Ngày lễ cấm đánh nhau.
- Danh xưng (Ser, Cha, Lãnh chúa).
- Chữ: "phép", "võ nghệ", "tiếng trong vùng".

**Thứ tự gợi ý,** nếu bạn đồng ý chia:
1. Đổi chữ ra khỏi lõi (dòng 13, 14, 11): rẻ, không đổi dữ liệu kiếm hiệp.
2. Sửa hai báo nhầm (dòng 4, 18).
3. Tách tầng và truyền thừa thành gói KH (dòng 1, 5).
4. Sổ lời thề và nơi chốn đổi chủ (dòng 8–10): lớn nhất, có nguồn tốt nhất.
5. Phần còn lại của gói TC.

## 4. Câu hỏi cho bạn

1. **Phép hiếm nằm cùng khối với võ nghệ, hay tách thành khối riêng?** Gộp thì đơn giản; tách thì nhãn và phép kiểm rõ hơn (phép có "bị coi là", võ nghệ thì không).
2. **Giá của phép có cần là con số theo dõi được** (tuổi thọ còn bao nhiêu năm, dùng hết thì chết), hay chỉ cần ghi "đã trả lần này"? Con số thì kiểm được, nhưng bó tay tác giả hơn.
3. **Sổ lời thề nên vào lõi hay gói trung cổ?** Tôi nghiêng về lõi, vì kiếm hiệp có thề độc và kết nghĩa. Nhưng thế giới kiếm hiệp mẫu hiện không dùng.
4. **Phá lời thề và phá ấn tín:** lỗi hay chỉ cảnh báo? Tôi đề xuất cảnh báo, vì phá thề thường là cốt truyện.
5. **Mức "trung cổ thật" bạn muốn đến đâu?** Lễ thề chư hầu, thái ấp và ấn tín xưng tội trong thế giới mẫu dựa trên hiểu biết chung của tôi. Hai nguồn đã đọc không nói đến chúng. Có cần tìm thêm nguồn (sách sử về chế độ phong kiến) trước khi làm thành phép kiểm không?
6. **Tình yêu cung đình** có cần trong bản đầu không? Nguồn hiện rất mỏng.
7. **Tên cấm:** danh sách hiện có 31 tên (Arthur và một ít tên lịch sử như Charlemagne, Roland). Bạn muốn thêm tên thánh, tên vua có thật, tên địa danh châu Âu có thật không? Nếu thêm tên ngắn thì cần sửa cách so trước (dòng 18).
8. **Tên Tây trong truyện tiếng Việt:** giữ nguyên chữ Tây (Aldwen Corrow) như mẫu, hay phiên âm, hay đặt tên thuần Việt kiểu dịch truyện cũ? Câu này ảnh hưởng tới khuôn đặt tên và phép kiểm tên.
9. **Thế giới mẫu này có đáng duyệt làm mẫu thử khuôn** (như sample-wuxia), hay chỉ giữ làm bằng chứng cho bảng này?

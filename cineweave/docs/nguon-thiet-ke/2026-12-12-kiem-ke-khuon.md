# Kiểm kê khuôn memory: phần nào chung, phần nào riêng kiếm hiệp (2026-12-12)

Mục đích: trước khi thêm thể loại "trung cổ pha phép hiếm", đi qua từng trường của khuôn hiện tại và xếp nó vào một trong ba nhóm.

| Nhãn | Nghĩa | Ví dụ dễ hiểu |
|---|---|---|
| **CHUNG** | Thể loại nào cũng cần, chữ cũng trung tính | "người chết không được có mặt trong cảnh": truyện kiếm hiệp hay truyện hiệp sĩ đều thế |
| **KH** | Chỉ có nghĩa trong kiếm hiệp | "lên tầng tâm pháp mà không giữ bí kíp" |
| **CHUNG-chữ-KH** | Ý thì chung, nhưng tên trường, nhãn trên thẻ hay câu báo lỗi đang viết bằng chữ kiếm hiệp | "danh tiếng" là ý chung, nhưng thẻ in "tiếng trên giang hồ" |

Tôi đọc code (`authormem/*.py`), không chỉ README. Số dòng là số dòng trong file ngày 2026-12-12. Ví dụ lấy từ `worlds/sample-wuxia`, trừ khi ghi khác.

Một phát hiện phụ: có 13 trường mà thế giới mẫu ghi nhưng code không đọc ở đâu cả (mục G). Chúng chỉ là chữ để người đọc file xem. Writer không bao giờ thấy chúng trên thẻ.

## A. Các phần của thế giới (`world/*.json`)

| Phần, trường | Ở đâu trong code | Nhãn | Ví dụ |
|---|---|---|---|
| `meta.calendar.days_per_year`, `seasons` | `loader.py` 85–90 (`calendar`); mặc định mùa là `["thu","đông","xuân","hạ"]` ở dòng 88 | CHUNG | 360 ngày, bốn mùa. Trung cổ còn cần ngày lễ (xem bảng chỗ khuôn hỏng) |
| `regions` (`id`, `name`, `climate`) | `loader.py` 39, 74; `climate` không đọc | CHUNG | Vân Bắc: "núi cao, lạnh" |
| `places` (`id`, `name`, `type`, `region`, `terrain`, `controlled_by`, `signature`) | `loader.py` 40; `checks.py` 40–42; thẻ ở `card.py` 129–134, 417–424 | CHUNG | Vọng Nguyệt Trấn, "chuông gió treo dưới mọi mái hiên" |
| `places[].spots` (`id`, `name`, `detail`) | `loader.py` 44; lỗi SPOT ở `checks.py` 191 | CHUNG | "hiên nhà sư phụ" |
| `places[].controlled_by` | `checks.py` 42; thẻ "Thuộc về" ở `card.py` 421 | CHUNG, nhưng **cố định**: không có loại thay đổi nào đổi được nó | Hàn Nha Lĩnh thuộc Thiết Kiều Bảo |
| `routes` (`from`, `to`, `days`) | `state.py` 260–279; lỗi TRAVEL ở `checks.py` 182–187 | CHUNG | Vọng Nguyệt → Lạc Nhạn: 1 ngày |
| `factions` (`id`, `name`, `type`, `base`, `leader_name`, `creed`) | `loader.py` 41, 80–81; `type` và `creed` không đọc | CHUNG | Thính Tuyết Môn, "mỗi đời chỉ truyền tâm pháp cho một đệ tử" (creed không lên thẻ) |
| `factions[].standing` (`reputation`, `truth`) | `state.py` 22–23; thẻ ở `card.py` 220–226, 442 | CHUNG-chữ-KH: thẻ in "tiếng trên giang hồ" | Thiết Kiều Bảo: "tà phái" / thực ra "giữ cho đường núi không có cướp" |
| `factions[].goals` (`id`, `text`, `steps`, `start`) | `state.py` 24–25, 149–157; lỗi CLOCK ở `checks.py` 276–279 | CHUNG | "Gom đủ hai quyển Thính Tuyết Tâm Pháp", 3 bước |
| `faction_relations` (`a`, `b`, `relation`) | `state.py` 28–29; `checks.py` 48–50 | CHUNG | "trung lập" |
| `power.sources`, `power.ranking` | không đọc | KH (chữ: nội công, kiếm pháp) | "Nội công quyết định ai trụ được lâu" |
| `power.skills` (cả khối) | `loader.py` 42 (`ix["skills"]`); nhãn phần "Võ công" ở `loader.py` 100 | CHUNG-chữ-KH: "sức mạnh có tên và có giá" thì chung; tên "võ công" thì không | Thính Tuyết Tâm Pháp |
| `skills[].kind` | `card.py` 165 (vào JSON của thẻ, không in ở dạng lines) | CHUNG | "nội công" |
| `skills[].owner_faction` | `checks.py` 52, 120 | KH theo cách dùng: "phái giữ môn võ" | Thính Tuyết Kiếm thuộc Thính Tuyết Môn |
| `skills[].levels`, `level_notes` | `state.py` 116–118 (LEVEL); `checks.py` 313–316 (LEVEL_NOTES); thẻ in "tầng X/Y" ở `card.py` 331 | KH: tầng là cách đo của võ công | Thính Tuyết Tâm Pháp 3 tầng |
| `skills[].cost` | `card.py` 165, 336 | CHUNG | "Mỗi tầng lấy đi một phần cảm giác nóng lạnh ở tay" |
| `skills[].limits`, `weakness`, `source`, `duration` | `card.py` 167–169, 334–337; SKILL_SHAPE ở `checks.py` 265–269 | CHUNG (từ Sanderson, không riêng kiếm hiệp) | "không làm vết thương lành nhanh hơn" |
| `skills[].weapon` + `items[].weapon_type` | lỗi WEAPON ở `checks.py` 193–197 | CHUNG | Đoạn Kiều Đao cần "đao" |
| `skills[].counters` | chỉ kiểm mã có tồn tại, `checks.py` 53–54 | CHUNG | Yến Hồi Bộ khắc Đoạn Kiều Đao |
| `skills[].acquired_by` | không đọc | CHUNG (chữ tự do) | "Gia truyền họ Khuất" |
| `skills[].transmission.by` (`master`, `family`, `manual`) | `checks.py` 116–123; nhãn `TRANSMIT_VI` ở `base.py` 13 **không dùng ở đâu** | KH: sư truyền, gia truyền, bí kíp | Đoạn Kiều Đao: `family` |
| `transmission.family` | `checks.py` 122: `ch["name"].startswith(family)` | KH: **giả định họ đứng đầu tên** (Khuất Bá Lâm) | "Khuất" |
| `transmission.manuals` | lỗi MANUAL ở `state.py` 120–123 | KH: bí kíp cho từng tầng | tầng 2 cần quyển thượng và quyển hạ |
| `transmission.restricted`, `deviation` | không đọc | KH | "luyện vội thì kinh mạch lạnh dần" |
| `items` (`id`, `name`, `kind`, `holder`, `detail`) | `state.py` 30–31, 134–135; thẻ ở `card.py` 183–186; `kind` không đọc | CHUNG | kiếm sắt cũ, "lưỡi mẻ một chỗ gần chuôi" |
| `secrets` (`id`, `text`, `from_scene`) | `state.py` 80–100; SECRET, SECRET_EARLY ở `checks.py` 155–163, 201–210 | CHUNG | "Khuất Mộ Vân ... là người giết Mạc Cô Chu" |
| `naming.banned_names`, `pattern` | NAME_BANNED ở `checks.py` 135–141 và `draft.py` 52–54; `pattern` không đọc | CHUNG, nhưng cách so là **chuỗi con** (`if b in name`, dòng 138) | "Thiếu Lâm", "Võ Đang" |
| `narrative_style` | `card.py` 157, 460; BLOCKS ở `checks.py` 336 | CHUNG | "Ngôi thứ ba, bám sát một nhân vật" |
| `hard_rules` (`id`, `text`) | chỉ in lên thẻ, `card.py` 158, 461 | CHUNG (code không kiểm được) | "Không có phép thuật, thần tiên hay yêu quái" |
| `scene_patterns` | không đọc | CHUNG (đang trống) | `[]` |
| `themes` (`id`, `question`, `in_power`, `in_relations`) | `card.py` 123, 156; `in_power` và `in_relations` không đọc | CHUNG | "ơn cứu mạng và thù giết thầy..." |
| `society` (`titles`, `etiquette`, `money`, `law`, `belief`) | `card.py` 159, 280–281, 462 | CHUNG; các khoá cố định, chữ bên trong tự do | "Quan phủ không lên núi; ân oán giang hồ tự xử" |
| `prehistory` (`id`, `when`, `text`, `involves`, `secret`) | `checks.py` 72–75; `card.py` 160–161 | CHUNG | "20 năm trước chặng 1" |

## B. Trường của nhân vật (`characters/*.json`)

| Trường | Ở đâu | Nhãn | Ví dụ |
|---|---|---|---|
| `id`, `name` | `loader.py` 47, 77 | CHUNG | `c_han`, "Đàm Thu Hàn" |
| `age_at_start` | tuổi trên thẻ, `card.py` 137 | CHUNG | 19 |
| `gender` | lỗi GENDER ở `checks.py` 149 | CHUNG | "nam" |
| `pronoun` | PRONOUN ở `checks.py` 151; thẻ ở `card.py` 304 | CHUNG | "hắn", "y", "nàng" |
| `faction` | `checks.py` 62, 120; thẻ ở `card.py` 220 | CHUNG; nhưng TRANSMISSION hiểu nó là "phái" | `f_thinhtuyet` |
| `role`, `want`, `wound` | thẻ ở `card.py` 138–139; WANT ở `checks.py` 318 | CHUNG | muốn "Tìm ra và giết kẻ đã giết sư phụ" |
| `voice` (`register`, `catchphrase`, `address`) | thẻ ở `card.py` 178–182, 357–360 | CHUNG | Hàn gọi Lâm là "sư huynh" |
| `can_be_pov` | lỗi POV ở `checks.py` 176 | CHUNG | `true` |
| `initial.place` | `state.py` 47 | CHUNG | `p_vongnguyet` |
| `initial.skills` | `state.py` 37; dùng tên "võ công" khi in | CHUNG-chữ-KH | `{"k_kiem": 1}` |
| `initial.knows`, `injuries`, `memories` | `state.py` 38–41 | CHUNG | Lâm biết `s_killer` từ đầu |
| `initial.relations` (`type`, `feeling`, `debts`, `grudges`, `hiding`, `obstacle`) | `state.py` 12–13, 42–46 | CHUNG; chữ trên thẻ là "nợ ân", "mang thù" (`card.py` 347–350) | Lâm với Vân: "cha con", "sợ và oán" |
| `look` (`build`, `face`, `marks`, `dress`, `habit`) | `base.py` 8; LOOK ở `checks.py` 295 | CHUNG | "miết ngón cái lên chuôi kiếm khi nghĩ" |
| `arc` (`start`, `end`) | ARC, ARC_END ở `checks.py` 297–301 | CHUNG | "Sư huynh là người duy nhất trên đời có thể tin" |
| `standing` (`reputation`, `truth`) | `state.py` 48–49; thẻ "tiếng trên giang hồ" | CHUNG-chữ-KH | Lâm: "đệ tử Thính Tuyết hay cười, dễ tin" |
| `status`, `source` | `loader.py` 66–67, 154–164 | CHUNG | `"reviewed"` |

## C. Hành trình, chặng, cảnh, chương, tuyến (`journey/*.json`)

| Trường | Ở đâu | Nhãn | Ví dụ |
|---|---|---|---|
| `journey.theme`, `start_day`, `complete` | `checks.py` 77, 280; `state.py` 17 | CHUNG | `"complete": true` bật các cảnh báo cuối truyện |
| `journey.start`, `end` | không đọc | CHUNG | "Đàm Thu Hàn là đệ tử út..." |
| `chapters` (`n`, `title`, `scenes`, `ends_on`) | CHAPTER ở `checks.py` 228–249; thẻ ở `card.py` 260–264 | CHUNG | Chương 1 "Chuông gió" |
| `threads` (`id`, `name`, `question`) | THREAD ở `checks.py` 250–253; THREAD_OPEN, THREAD_IDLE | CHUNG | "Báo thù cho sư phụ" |
| Chặng: `n`, `place`, `trial`, `realised`, `stakes`, `stakes_level` | `card.py` 127, 248, 455–456; STAKES ở `checks.py` 322–327 | CHUNG; hợp với cấu trúc "cuộc phiêu lưu từng chặng" (quest) | "Sư phụ bị giết ngay trong đêm" |
| Chặng: `gained`, `lost` | không đọc | CHUNG | "quyển thượng tâm pháp" |
| Cảnh: `id`, `place`, `spot`, `days_before`, `present`, `pov` | `state.py` 205, 216–217; DEAD, TRAVEL, POV, PRESENT_MAX | CHUNG | `s1-1`, có mặt Hàn và Mạc |
| Cảnh: `thread`, `thread_resolves` | `state.py` 214–215 | CHUNG | `th_thu` |
| Cảnh: `mood` (`in`, `out` cho từng người) | MOOD ở `checks.py` 302–304 | CHUNG | "mệt, mừng vì sắp về nhà" → "chết lặng" |
| Cảnh: `extras` (`label`, `count`, `faction`, `fate`) | `card.py` 144–145, 298–300 | CHUNG | "lính gác bảo", 4 người |
| Cảnh: `summary`, `theme_note` | thẻ | CHUNG | "Chưa có ơn, mới chỉ có thù" |
| Cảnh: `secrets_in_play`, `acts_on_secrets` | SECRET, SECRET_EARLY | CHUNG | Hàn hành động theo `s_killer` |
| Cảnh: `uses_skills` (`who`, `skill`, `decisive`) | SKILL, WEAPON, FORESHADOW | CHUNG-chữ-KH: lỗi viết "chưa học" | Khuất Mộ Vân dùng Đoạn Kiều Đao |
| Cảnh: `uses_items`, `recalls` | ITEM, RECALL | CHUNG | Hàn gợi lại `m_duongdao` |
| Cảnh: `value` (`name`, `in`, `out`) | VALUE, VALUE_FLAT | CHUNG (từ McKee) | "sự yên ổn" từ + sang − |
| Cảnh: `told_as` | `base.py` 16; CHAPTER | CHUNG | `flashback` |
| Cảnh: `events[]` (`id`, `text`, `changes`) | `state.py` 211–213 | CHUNG | "Mạc Cô Chu trao quyển thượng..." |

## D. Loại thay đổi (`events[].changes[].type`, xử lý ở `state.py` 53–192)

| Loại | Trường | Dòng | Nhãn | Ví dụ |
|---|---|---|---|---|
| `relation` | `from`, `to`, `set`, `add_debt`, `settle_debt`, `add_grudge` (`text`, `for`), `settle_grudge` | 59–79 | CHUNG, nhưng `for` chỉ nhận `self, family, school, friend, justice` (`base.py` 11); `school` = "sư môn" | Hàn mang thù Vân "giết sư phụ", báo cho `school` |
| `knowledge` | `who`, `secret`, `to` (`none/suspects/knows`), `how` (`saw/told/inferred/overheard`), `from` | 80–95 | CHUNG | Hàn biết `s_killer`, nghe kể từ Vân |
| `reveal` | `secret`, `to` | 96–100 | CHUNG | người đọc biết `s_ha` |
| `false_belief` | `who`, `id`, `holds`, `about`, `how`, `drop` | 101–114 | CHUNG | Vân tin "Lâm nhi ... sẽ không rút đao chống lại họ Khuất" |
| `power` | `who`, `skill`, `level` | 115–124; thẻ "đạt tầng" ở `card.py` 48 | KH: lên tầng, cần bí kíp | Hàn lên tầng 2 tâm pháp |
| `injury` | `who`, `add`, `heal` | 125–133 | CHUNG | "vai phải trúng đao" |
| `item` | `item`, `to` | 134–135 | CHUNG | kiếm sắt cũ về tay Vân |
| `faction` | `a`, `b`, `relation` | 136–137 | CHUNG | |
| `plant`, `payoff` | `id`, `text` / `plant` | 138–141, 163–169 | CHUNG | "vết chém chéo từ vai trái xuống" |
| `development` | `id`, `status` (`open/advanced/blocked`) | 142–148 | CHUNG | |
| `clock` | `faction`, `goal`, `advance` | 149–157 | CHUNG | Thiết Kiều Bảo lùi 1 bước |
| `reputation` | `who`, `to` | 158–162; thẻ "Tiếng ... trên giang hồ" ở `card.py` 79 | CHUNG-chữ-KH | |
| `memory` | `who`, `id`, `text` | 170–172 | CHUNG | "tiếng chuông gió ... đêm ông mất" |
| `time` | `days` | 173–174 | CHUNG | 30 ngày |
| `status` | `who`, `to` (chỉ `dead` có nghĩa với code) | 175–176 | CHUNG | Mạc Cô Chu `dead` |
| `look` | `who`, `key`, `value` | 177–178 | CHUNG | "sẹo đao chéo trên vai phải" |
| `belief` | `who`, `to` | 179–180 | CHUNG | Yên: "Có những việc phải làm dù cha cấm" |
| `question`, `answer` | `id`, `text` / `question` | 181–190 | CHUNG | "Ai giết Mạc Cô Chu?" |
| loại khác | — | 191–192: lỗi CHANGE | — | thử `oath` → "loại thay đổi không hợp lệ: oath" |

## E. Bộ kiểm

### Lỗi (chặn cắt thẻ)

| Mã | Kiểm gì | Ở đâu | Nhãn | Ví dụ lỗi |
|---|---|---|---|---|
| REF | mã không tồn tại, trùng mã cảnh | `checks.py` 32–113, 157 | CHUNG | "không tìm thấy chars: c_x" |
| NAME_BANNED | tên chứa tên cấm (chuỗi con) | `checks.py` 135–141 | CHUNG; cách so chuỗi con gây báo nhầm (xem bảng chỗ hỏng) | |
| NAME_DUP | trùng tên cùng loại | `checks.py` 143–146 | CHUNG | |
| GENDER | thiếu giới tính | `checks.py` 149 | CHUNG | |
| SECRET_EARLY | biết hoặc nhắc bí mật trước `from_scene` | `checks.py` 159–163, 204–207 | CHUNG | |
| PRESENT_MAX | quá 5 người có mặt | `checks.py` 171 | CHUNG | |
| POV | điểm nhìn vắng mặt hoặc không được làm điểm nhìn | `checks.py` 173–177 | CHUNG | |
| DEAD | người chết có mặt | `checks.py` 179 | CHUNG | |
| TRAVEL | đi nhanh hơn đường cho phép | `checks.py` 181–187 | CHUNG | |
| SKILL | dùng sức mạnh chưa có | `checks.py` 188–190 | CHUNG-chữ-KH ("chưa học") | |
| SPOT | chỗ cụ thể không thuộc địa điểm | `checks.py` 191 | CHUNG | |
| WEAPON | dùng chiêu cần binh khí mà không cầm | `checks.py` 193–197 | CHUNG | |
| ITEM | dùng vật không giữ | `checks.py` 198–200 | CHUNG | |
| SECRET | hành động theo bí mật chưa biết | `checks.py` 208–210 | CHUNG | |
| VALUE | dấu giá trị không phải + hay − | `checks.py` 214–216 | CHUNG | |
| RECALL | gợi ký ức chưa có | `checks.py` 217–219 | CHUNG | |
| CHAPTER | chương không phủ đủ cảnh, kể lệch mà không ghi | `checks.py` 228–249 | CHUNG | |
| THREAD | cảnh không thuộc tuyến | `checks.py` 250–253 | CHUNG | |
| CLOCK | mục tiêu thiếu chữ, vượt số bước | `checks.py` 276–279; `state.py` 153–155 | CHUNG | |
| DEBT, GRUDGE | trả nợ hay thù không có; thù thiếu "báo cho ai" | `state.py` 68, 72, 79 | CHUNG-chữ-KH (danh sách `for` có `school`, không có lãnh chúa) | |
| KNOW_DOWN | hiểu biết đi lùi | `state.py` 83, 98 | CHUNG | |
| CHANGE | loại thay đổi hay cách biết không hợp lệ | `state.py` 87, 112, 192 | CHUNG | |
| FALSE | bỏ niềm tin sai không có, trùng mã | `state.py` 107–109 | CHUNG | |
| LEVEL | vượt số tầng | `state.py` 118 | KH | "chỉ có 3 tầng, không có tầng 4" |
| MANUAL | lên tầng mà không giữ bí kíp | `state.py` 123 | KH | |
| INJURY | chữa vết thương không có | `state.py` 133 | CHUNG | |
| DEV | mạch dở sai trạng thái | `state.py` 144–146 | CHUNG | |
| PAYOFF, ANSWER | trả chi tiết hay câu hỏi chưa mở | `state.py` 166, 187 | CHUNG | |

### Cảnh báo

| Mã | Ở đâu (`checks.py`) | Nhãn |
|---|---|---|
| PRONOUN | 151 | CHUNG |
| TRANSMISSION | 116–123, 213, 256–258 | KH (phái, họ đứng đầu tên; câu báo có chữ "sư truyền") |
| ABSENT_ACTOR | 220–224 | CHUNG |
| VALUE, VALUE_FLAT | 259–264 | CHUNG |
| SKILL_SHAPE | 265–269 | CHUNG-chữ-KH ("võ công chưa có: ...", và đòi `transmission`) |
| FORESHADOW | 270–275 | CHUNG (chỉ đếm lần *dùng*, không đếm lời đồn) |
| THREAD_OPEN, QUESTION_OPEN, READER_BEHIND, FALSE_LEFT, ARC_END | 280–301 (chỉ khi `complete`) | CHUNG |
| LOOK, ARC, MOOD, WANT, SHEET_LONG | 294–321 | CHUNG |
| THREAD_IDLE, PLANT_OPEN | 305–312, 328–331 | CHUNG |
| LEVEL_NOTES | 313–316 | KH ("chưa mô tả tầng ...") |
| STAKES | 322–327 | CHUNG |
| BLOCKS | 332–342 | CHUNG |

### Kiểm bài viết (`draft.py`)

| Mã | Dòng | Nhãn |
|---|---|---|
| NAME_BANNED (lỗi) | 52–54 | CHUNG; so chuỗi con |
| NAME_OUTSIDE (lỗi) | 56–59 | CHUNG |
| NAME_UNKNOWN (cảnh báo) | 62–69 | CHUNG |
| REPEAT (cảnh báo) | 70–77 | CHUNG |
| PERSON (cảnh báo: "tôi" ngoài lời thoại) | 78–79 | CHUNG cho tiếng Việt ngôi thứ ba |

## F. Chữ in ra cho writer và người đọc (thẻ, bảng trạng thái)

| Chỗ | Chữ hiện tại | Nhãn |
|---|---|---|
| `card.py` 331, `report.py` 49 | "Thính Tuyết Tâm Pháp tầng 2/3" | KH |
| `card.py` 340 | "chưa có võ công đáng kể" | KH |
| `card.py` 48 | "đạt tầng 2 ..." | KH |
| `card.py` 79, 442; `report.py` 72 | "tiếng trên giang hồ", "Danh tiếng trên giang hồ" | CHUNG-chữ-KH |
| `card.py` 116 (từ chối mục chưa duyệt) | "võ công Thính Tuyết Tâm Pháp" | CHUNG-chữ-KH |
| `card.py` 347–350, `report.py` 29–31 | "nợ ân", "mang thù (sư môn)" | CHUNG-chữ-KH |
| `loader.py` 100, 133–135 | phần "Võ công"; "Truyền thừa ... bí kíp phải cầm; người học sai phái hay sai họ" | KH |
| `loader.py` 149–151 | "Thứ bậc cao thủ" trong danh sách chưa làm | KH |
| `base.py` 13 | `TRANSMIT_VI` ("sư truyền", "gia truyền", "theo bí kíp"): khai báo mà **không dùng**; "sư truyền" chỉ hiện trong câu cảnh báo TRANSMISSION | KH, code thừa |
| `cli.py` 25 | lệnh, tiêu đề | CHUNG |

## G. Trường có trong mẫu mà code không đọc

`power.sources`, `power.ranking`, `skills[].acquired_by`, `transmission.restricted`, `transmission.deviation`, `factions[].type`, `factions[].creed`, `regions[].climate`, `items[].kind`, `themes[].in_power`, `themes[].in_relations`, `naming.pattern`, `scene_patterns`, `journey.start`, `journey.end`, chặng `gained`, `lost`. Tôi kiểm bằng `grep` trên `authormem/*.py` ngày 2026-12-12.

Hệ quả cho trung cổ: những thứ quan trọng nhất của thể loại, như giáo lý của Giáo hội hay châm ngôn của một dòng họ, sẽ tự nhiên được ghi vào `creed`. Nhưng `creed` không bao giờ lên thẻ.

## Tóm tắt

- Phần lõi (vị trí, thời gian, người có mặt, bí mật và ma trận hiểu biết, người đọc, niềm tin sai, giá trị xoay, chương, tuyến, mạch dở, ân oán, đồng hồ thế lực, danh tiếng và bản chất) là **CHUNG**. Đó là phần lớn code.
- Phần riêng kiếm hiệp gom ở một chỗ: **khối `power.skills` với tầng và truyền thừa** (`levels`, `level_notes`, `transmission`, `manuals`, `owner_faction`). Kèm theo là các lỗi và cảnh báo LEVEL, MANUAL, TRANSMISSION, LEVEL_NOTES, và một phần SKILL_SHAPE.
- Phần chung nhưng chữ kiếm hiệp gồm "giang hồ", "võ công", "tầng", "nợ ân, mang thù", và `for: school`. Đây là việc đổi chữ, không phải đổi cấu trúc.

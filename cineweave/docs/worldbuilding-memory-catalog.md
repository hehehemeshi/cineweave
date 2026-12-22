# Danh mục các thành phần memory dựng thế giới (author-memory)

Cập nhật 2026-12-17. Tài liệu này liệt kê **mọi thành phần memory dựng thế giới** đã được bàn cho author-memory, và ghi mỗi thành phần đã vào memory thật hay chưa, nằm ở đâu.

**Nguồn đã đọc:**
- `[N]`: cuộc trao đổi thiết kế ban đầu (`docs/memory-design-thao-luan.md`), N là số ở tiêu đề `######## [N]` của lượt người dùng; câu trả lời ngay sau tiêu đề đó.
- `KBS`: `docs/nguon-thiet-ke/run-2026-12-12-story-memory.md` (DOC, Re3, Agents' Room).
- `KBW`: `docs/nguon-thiet-ke/run-2026-12-12-worldbuilding-memory.md` (NarraWorld, DOME, McKee, Sanderson, kiếm hiệp).
- `DX #k`: `docs/nguon-thiet-ke/2026-12-12-de-xuat-thay-doi.md`, mục k (18 thay đổi đề xuất; cùng nội dung với KBW).
- `KK`: `docs/nguon-thiet-ke/2026-12-12-kiem-ke-khuon.md` (kiểm kê từng trường, chung hay riêng kiếm hiệp).
- `CH #k`: `docs/nguon-thiet-ke/2026-12-12-cho-khuon-hong.md`, dòng k của bảng chỗ hỏng khi thêm trung cổ.
- `HS`: `docs/nguon-thiet-ke/2026-12-12-dac-ta-ho-so-tac-gia.md` (đặc tả hồ sơ tác giả), số là mục.
- `SCH Sk`: `schema/memory.schema.json` và `scripts/make_schema.py`, phần S1–S11 duyệt ngày 2026-12-15.
- `README`: `docs/memory-layer.md`.

**Đối chiếu với memory thật:** schema `schema/memory.schema.json` và hai thế giới có dữ liệu `worlds/elder-thirty`, `worlds/tale-e2e` (các file `world/`, `characters/`, `journey/`, `visual/`; bỏ qua `.history`). "Có dữ liệu" nghĩa là ít nhất một trong hai thế giới này có giá trị; thế giới mẫu `sample-wuxia`, `sample-medieval` không tính. Mọi ví dụ được chép từ file thật và đã được kiểm bằng script (giá trị dài chỉ chép một đoạn liền, không sửa chữ nào).

**Trạng thái:**
- `có trong schema và có dữ liệu`: schema có trường, và elder-thirty hoặc tale-e2e có giá trị. Cột "Ở đâu" ghi `$def` và trường.
- `có trong schema, chưa có dữ liệu`: schema có trường, hai thế giới chưa dùng.
- `có trong code, chưa có trong schema`: trạng thái thêm vào cho đúng sự thật: code `authormem/` đã làm (trường, lệnh hay phép kiểm), nhưng schema không mô tả nó. Gồm cả các phép kiểm và cơ chế thẻ cảnh, vốn không phải trường dữ liệu.
- `chỉ bàn, chưa làm`: mới bàn, không có trong schema hay code.
- `bỏ`: đã bàn rồi quyết không làm; lý do ở cột "Ở đâu".

Không tính vào danh mục: phần train model, đánh giá văn, chọn bản nháp và các bước pipeline khác. Chúng có trong cuộc trao đổi nhưng không phải thành phần memory.

**Tổng:** 291 thành phần. có trong schema và có dữ liệu: 154; có trong schema, chưa có dữ liệu: 40; có trong code, chưa có trong schema: 40; chỉ bàn, chưa làm: 50; bỏ: 7.

## 1. Thế giới, địa lý và đặt tên

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Bản đồ vùng (`regions`) | Danh sách các vùng lớn của thế giới | [73] [98] [193] | có trong schema và có dữ liệu | `world_part.regions[].name` (world/places.json) | `the Holmdale` (elder-thirty/world/places.json) |
| Khí hậu vùng (`climate`) | Thời tiết đặc trưng của vùng | [73] [98] [193]; KK mục G (code không đọc) | có trong schema và có dữ liệu | `world_part.regions[].climate` | `spring: cold clear nights with white frost on the grass` (elder-thirty/world/places.json) |
| Vùng nào giáp vùng nào | Quan hệ kề nhau giữa các vùng | [73] [98] [193] | chỉ bàn, chưa làm | không có trường; chỉ có `routes` giữa địa điểm | — |
| Đường đi và số ngày (`routes`) | Hai địa điểm cách nhau bao nhiêu ngày đi | [73] [193] [519] | có trong schema và có dữ liệu | `world_part.routes[].from/to/days/note` | `a long day's walk on the keepers' path to the charcoal-burners' hearth` (elder-thirty/world/places.json) |
| Tên và loại địa điểm (`name`, `type`) | Thẻ địa điểm: tên riêng và loại (trấn, núi, sơn trang...) | [73] [98] [193] | có trong schema và có dữ liệu | `world_part.places[].name/type` | `keeper's stead` (elder-thirty/world/places.json) |
| Địa thế (`terrain`) | Hình dạng đất đai, vị trí so với nơi khác | [73] [193] | có trong schema và có dữ liệu | `world_part.places[].terrain` | `a small clearing at the west edge of Ashenleigh wood` (elder-thirty/world/places.json) |
| Thế lực cai quản (`controlled_by`) | Ai giữ địa điểm lúc đầu truyện | [73] [193]; CH #10 | có trong schema và có dữ liệu | `world_part.places[].controlled_by` | `f_greyhallow` (elder-thirty/world/places.json) |
| Chi tiết đặc trưng (`signature`) | Một chi tiết giác quan nhận ra nơi đó | [73] [193] | có trong schema và có dữ liệu | `world_part.places[].signature` | `the spring talks to itself all night, and the elder flowers smell sweet and sour` (elder-thirty/world/places.json) |
| Nơi chốn bên trong địa điểm (`spots`) | Chỗ cụ thể (hiên nhà, ngục, thư phòng) mà cảnh dùng | [573] [581] | có trong schema và có dữ liệu | `world_part.places[].spots[].name/detail` | `the keepers' house` (elder-thirty/world/places.json) |
| Nơi chốn đổi người giữ (`hold`) | Sự kiện đổi người đang giữ một nơi | CH #10 | có trong schema, chưa có dữ liệu | `change` type `hold` (`place`, `to`) | — |
| Thái ấp (`fief`, `service`) | Đất ban từ ai, cho ai, đổi lại phục vụ gì (gói trung cổ) | CH #10 | có trong schema, chưa có dữ liệu | `change` type `oath`: `fief`, `service` | — |
| Bố cục chỗ (`spot_layout`) | Mốc trong một chỗ và trục hướng, để dàn cảnh và giữ luật 180 độ | SCH S2 | có trong schema, chưa có dữ liệu | `$defs.spot_layout` (landmarks, axis); chưa được nối vào `places` | — |
| Khuôn đặt tên (`naming.pattern`) | Cấu trúc tên, ví dụ tên Hán-Việt hai chữ + chữ chỉ địa hình | [73] [86] [98] [193]; KK mục G | có trong schema và có dữ liệu | `world_part.naming.pattern` (bản tạm, code không đọc) | `Old English or Norse-sounding given names` (elder-thirty/world/rules.json) |
| Học khuôn tên từ tác giả (cách 4) | Rút cách tác giả đặt địa danh rồi sinh tên mới theo khuôn đó | [73] [86] [98] [174] | chỉ bàn, chưa làm | chờ kho văn; xem HS 2.1 | — |
| Frontier model sinh tên theo khuôn (cách 2) | Model lớn đề xuất tên và mô tả theo ràng buộc, người chọn | [73] [86] | chỉ bàn, chưa làm | chưa có lệnh sinh | — |
| Tự đặt tên bằng tay (cách 1) | Người tự đặt mọi tên và mô tả | [73] | bỏ | không chọn: chậm, khó đủ số lượng | — |
| Ghép tên bằng code (cách 3) | Ghép bảng chữ Hán-Việt với hậu tố sơn, lĩnh, cốc... | [73] | bỏ | không chọn: ra tên vô nghĩa, phải lọc; đã chọn cách 4 + 2 | — |
| Công cụ sinh thế giới mới từ khuôn (việc C) | Gõ một mô tả vùng, nhận về vài bộ tên, vùng đất, thế lực để duyệt | [1710] | chỉ bàn, chưa làm | để sau, chờ khuôn đặt tên thật | — |
| Danh sách tên cấm (`banned_names`) | Tên có thật và tên trong tác phẩm gốc không được dùng | [73] [98] [193] [519] | có trong schema và có dữ liệu | `world_part.naming.banned_names[]` | `Camelot` (elder-thirty/world/rules.json) |
| Tên cấm của chính tác giả | Mọi tên nhân vật và địa danh của tác giả gốc đều cấm | [73] [98]; HS 2.1 | chỉ bàn, chưa làm | danh sách hiện do máy tự liệt kê | — |
| Danh xưng đứng trước tên (`naming.titles`) | Ser, Sir, Lord... được phép đứng trước tên | CH #19 | có trong schema và có dữ liệu | `world_part.naming.titles[]` | `Sir` (elder-thirty/world/rules.json) |
| Địa danh hoàn toàn hư cấu hay pha thật | Câu hỏi về cách tác giả dùng địa danh | [73] [98] [193] | chỉ bàn, chưa làm | câu hỏi bỏ ngỏ, chờ kho văn | — |
| Tên Tây trong văn tiếng Việt | Giữ nguyên, phiên âm hay Việt hoá tên phương Tây | [1938] [1972] | chỉ bàn, chưa làm | đã quyết giữ nguyên (Aldwen); không có trường riêng | — |
| Ngôn ngữ của thế giới (`meta.lang`) | Truyện viết tiếng Anh hay tiếng Việt | SCH (make_schema.py) | có trong schema và có dữ liệu | `world_part.meta.lang` | `en` (elder-thirty/world/meta.json) |
| Thể loại / gói thể loại (`meta.genre`) | Chọn gói kiếm hiệp hay trung cổ pha phép | [111] [1710] [1725] [1731]; CH mục 3 | có trong schema và có dữ liệu | `world_part.meta.genre` | `medieval` (elder-thirty/world/meta.json) |
| Nhãn loại truyện (`meta.category`) | Nhãn FANTASY cho thế giới | SCH S8 | có trong schema và có dữ liệu | `world_part.meta.category` | `FANTASY` (elder-thirty/world/meta.json) |
| Lịch: số ngày mỗi năm, các mùa | Năm 360 ngày, bốn mùa, để tính ngày và mùa | [573] | có trong schema và có dữ liệu | `world_part.meta.calendar.days_per_year/seasons` | `autumn` (elder-thirty/world/meta.json) |
| Ngày có tên (lễ, giỗ) (`named_days`) | Ngày lễ, ngày giỗ trong lịch | [573]; CH #17 | có trong schema và có dữ liệu | `world_part.meta.calendar.named_days[]` | `the Feast of the Kindling` (elder-thirty/world/meta.json) |
| Tên tháng | Lịch có tên cho từng tháng | [573] | chỉ bàn, chưa làm | không có trường | — |
| Mốc bắt đầu truyện (`start_day`) | Ngày thứ mấy của lịch khi truyện mở | [111] [180] [193] | có trong schema và có dữ liệu | `journey.start_day` | `570` (elder-thirty/journey/journey.json) |
| Thời gian trôi (`time`) | Sự kiện ghi trôi qua bao nhiêu ngày | [174] [193] | có trong schema, chưa có dữ liệu | `change` type `time` (`days`); hai thế giới dùng `days_before` của cảnh | — |
| Khoảng cách giữa hai cảnh (`days_before`) | Số ngày từ cảnh trước tới cảnh này | [111] [519] | có trong schema và có dữ liệu | `stage.scenes[].days_before` | `2` (elder-thirty/journey/stage-01.json) |
| Thời điểm trong ngày (`time`) | Bình minh, chiều, đêm... của cảnh | SCH S1 | có trong schema và có dữ liệu | `$defs.scene_time` qua `stage.scenes[].time` | `afternoon` (elder-thirty/journey/stage-01.json) |
| Ánh sáng và bầu trời (`light`) | Nguồn sáng (ai cầm, đặt ở đâu), trời, trăng | SCH S1 | có trong schema và có dữ liệu | `$defs.scene_light` (sources, sky, moon, note) | `the hearth fire in the keepers' house, at the very end` (elder-thirty/journey/stage-01.json) |
| Nơi chốn quen thuộc phản ánh nhân vật | Gắn địa điểm quen thuộc với một nhân vật | [752] (`fof-m6-01`) | chỉ bàn, chưa làm | không có trường | — |

## 2. Phe phái và xã hội

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Thế lực: tên và loại | Môn phái, dòng họ, nhà lãnh chúa | [174] [193] [573] | có trong schema và có dữ liệu | `world_part.factions[].name/type` | `the House of Greyhallow` (elder-thirty/world/factions.json) |
| Căn cứ của thế lực (`base`) | Địa bàn chính | [193] [573] | có trong schema và có dữ liệu | `world_part.factions[].base` | `p_greyhallow` (elder-thirty/world/factions.json) |
| Người đứng đầu (`leader_name`) | Tên thủ lĩnh thế lực | [193] [573] | có trong schema và có dữ liệu | `world_part.factions[].leader_name` | `Ragnald of Greyhallow` (elder-thirty/world/factions.json) |
| Nối người đứng đầu với thẻ nhân vật | Thủ lĩnh là một nhân vật đầy đủ, không chỉ là cái tên | [573] | chỉ bàn, chưa làm | `leader_name` là chữ, không trỏ mã nhân vật | — |
| Tôn chỉ, tín điều (`creed`) | Câu tôn chỉ, giáo lý; in lên thẻ từ khi tách gói | [193]; KK mục G; CH #15 | có trong schema và có dữ liệu | `world_part.factions[].creed` | `What the lord needs, the land gives` (elder-thirty/world/factions.json) |
| Thành viên và thứ bậc nội bộ | Ai thuộc thế lực, ai trên ai | [573] | chỉ bàn, chưa làm | chỉ có `character.faction` | — |
| Chức vị, người kế vị, minh chủ võ lâm | Ngôi chưởng môn, người nối ngôi, minh chủ | [752]; DX #17; [1122] | chỉ bàn, chưa làm | để sau, chờ kho văn | — |
| Quy ước giang hồ (danh dự môn phái, thù giữa phái, tranh ngôi) | Cấu trúc giang hồ của truyện kiếm hiệp | [752]; [821] (phần C) | chỉ bàn, chưa làm | chỉ dùng làm danh sách câu hỏi kiểm lại trên tác phẩm | — |
| Ma trận thế lực (`faction_relations`) | Quan hệ giữa hai thế lực: liên minh, thù, thần phục | [92] [98] [174] [193] | có trong schema và có dữ liệu | `world_part.faction_relations[].relation` | `enmity since Lord Hulmar died at the Elder Well, denied the Cup` (elder-thirty/world/factions.json) |
| Đổi quan hệ thế lực (`faction`) | Sự kiện đổi quan hệ hai phái | [174] [193] | có trong schema và có dữ liệu | `change` type `faction` | `peace, sworn at the Elder Well` (elder-thirty/journey/stage-03.json) |
| Mục tiêu thế lực và đồng hồ (`goals`, `clock`) | Thế lực có mục tiêu và tiến độ, tiến cả khi vắng nhân vật chính | [752]; DX #7a | có trong schema và có dữ liệu | `world_part.factions[].goals[]` + `change` type `clock` | `Make the keeper of the Elder Well heal the lord's son Wulfric, willing or no` (elder-thirty/world/factions.json) |
| Trạng thái mục tiêu (`goals[].status`) | Mục tiêu đang mở hay đã xong | SCH (suy từ thế giới khác) | có trong schema, chưa có dữ liệu | `world_part.factions[].goals[].status` | — |
| Danh tiếng và bản chất thế lực (`standing`) | Tiếng chính/tà khác với thực chất | [752]; DX #16 | có trong schema và có dữ liệu | `world_part.factions[].standing.reputation/truth` | `its old steward Odric is poisoning the heir and means to rule the house himself` (elder-thirty/world/factions.json) |
| Đổi danh tiếng (`reputation`) | Sự kiện làm đổi tiếng của nhân vật hay thế lực | DX #16 | có trong schema, chưa có dữ liệu | `change` type `reputation` | — |
| Thế lực Giáo hội (`church`) | Đánh dấu thế lực là Giáo hội, để xét tà thuật | CH #16 | có trong schema, chưa có dữ liệu | `world_part.factions[].church` | — |
| Xã hội: tước vị (`society.titles`) | Hệ thống tước và cách gọi | [111] [174] [193] | có trong schema và có dữ liệu | `world_part.society.titles` | `Lord for the master of a hall, Sir before a knight's name` (elder-thirty/world/society.json) |
| Xã hội: lễ nghi (`etiquette`) | Lễ nghi, cách xưng hô, nghi thức thề | [111] [193] | có trong schema và có dữ liệu | `world_part.society.etiquette` | `A man who swears to serve a woman kneels and lays his sword across her hands` (elder-thirty/world/society.json) |
| Xã hội: tiền (`money`) | Đơn vị tiền và cách trả | [111] [193] | có trong schema và có dữ liệu | `world_part.society.money` | `silver pennies; the keepers take no pay for the Cup, only bread and wool` (elder-thirty/world/society.json) |
| Xã hội: luật (`law`) | Ai xét xử, luật lệ | [111] [193] | có trong schema và có dữ liệu | `world_part.society.law` | `the lord judges in his hall and may hang a man taken in his house by night` (elder-thirty/world/society.json) |
| Xã hội: tín ngưỡng (`belief`) | Tôn giáo, điều người ta tin | [111] [193] | có trong schema và có dữ liệu | `world_part.society.belief` | `the Church blesses the Elder Well as a holy spring` (elder-thirty/world/society.json) |
| Người ở thời khác nói và nghĩ khác | Lời nói, mối bận tâm theo thời đại và tầng lớp | [752] (`fof-m6-06`) | chỉ bàn, chưa làm | không có trường | — |
| In xã hội chỉ khi cảnh cần | Chia trường thẻ thành 'luôn có' và 'chỉ khi cảnh cần' | [686] | có trong code, chưa có trong schema | `card.py` (ngân sách độ dài bỏ khối ít quan trọng); không có cờ riêng cho xã hội | — |
| Lời thề (`oaths`, `oath`) | Ai thề với ai, thề gì; giữ, giải hay bội | CH #8, #9; [1752] | có trong schema và có dữ liệu | `character.initial.oaths[]` + `change` type `oath` (`act`) | `to keep the Elder Well and its keeper as warden, all his days` (elder-thirty/characters/c_gerwin.json) |
| Kiểu lời thề theo gói (`kind`) | Kết nghĩa, thề độc, chư hầu, lời nguyện, phục vụ quý bà | CH #8; README | có trong schema và có dữ liệu | `change` oath `kind`; `initial.oaths[].kind` | `vow` (elder-thirty/characters/c_gerwin.json) |
| Tình yêu cung đình (`love_service`, vật tin) | Phục vụ một quý bà, vật tin, giữ kín | CH #22; [1752] | có trong schema, chưa có dữ liệu | `change` oath `token`; `secret`, `confidants` chỉ có trong code | — |
| Nghi thức (`rites`) | Nghi lễ cần làm trước khi dùng phép | README (gói trung cổ) | có trong schema, chưa có dữ liệu | `world_part.power.rites[]` (rỗng ở cả hai thế giới), `stage.scenes[].rites[]` | — |
| Kiêng đánh nhau ngày lễ (`fight`) | Cảnh có đánh nhau; cảnh báo nếu rơi vào ngày lễ | CH #17 | có trong schema và có dữ liệu | `stage.scenes[].fight` + `named_days.kind` | `feast` (elder-thirty/world/meta.json) |
| Biết qua xưng tội (`how: confession`) | Cách biết riêng của trung cổ, tự buộc giữ kín | CH #12 | có trong schema, chưa có dữ liệu | `change` knowledge `how` (chuỗi tự do) | — |
| Biết mà bị buộc giữ kín (`bound`) | Ấn tín, lời thề giữ bí mật môn phái | CH #12 | có trong code, chưa có trong schema | `state.py`, cảnh báo `BOUND`; schema không có `bound` | — |
| Chiến tranh, vây thành, chuộc tù binh | Phần trung cổ chưa có | README; `packs/medieval.py` NOT_DEFINED | chỉ bàn, chưa làm | chờ kho văn | — |
| Toà án Giáo hội | Xét xử tà thuật, rút phép thông công | README; `packs/medieval.py` NOT_DEFINED | chỉ bàn, chưa làm | chờ kho văn | — |
| Cuộc truy tìm (quest), hội đấu thương | Khung truyện hiệp sĩ tương ứng kỳ ngộ, luận võ | [111] | chỉ bàn, chưa làm | bảng đối chiếu thể loại; không có trường | — |
| Bộ quy tắc hiệp sĩ (thay hiệp nghĩa) | Quy tắc danh dự của hiệp sĩ | [111] [1710] | chỉ bàn, chưa làm | không có trường; chỉ là chữ trong `society`/`creed` | — |

## 3. Hệ thống sức mạnh và phép

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Nguồn sức mạnh (`power.sources`) | Các loại sức mạnh của thế giới | [86] [98] [193] | có trong schema và có dữ liệu | `world_part.power.sources[]` (code không đọc) | `craft of arms` (elder-thirty/world/power.json) |
| Thứ bậc (`power.ranking`) | Ai hơn ai, mô tả bằng lời | [86] [98] [519] | có trong schema và có dữ liệu | `world_part.power.ranking` (một câu, code không đọc) | `Knights are known by their deeds, not by grades.` (elder-thirty/world/power.json) |
| Thứ bậc cao thủ thành danh sách có kiểm / bảng xếp hạng | Danh sách ai hơn ai để kết quả giao đấu không trái thứ bậc | [519] [686] [752]; DX #18 | bỏ | không có nguồn học thuật; `packs/wuxia.py` NOT_DEFINED | — |
| Tên và loại sức mạnh (`name`, `kind`) | Môn võ hay phép có tên, thuộc loại nào | [86] [519] | có trong schema và có dữ liệu | `world_part.power.skills[].name/kind` | `the healing of the Elder Cup` (elder-thirty/world/power.json) |
| Làm được gì (`does`) | Mô tả việc sức mạnh làm được khi không có tầng | CH #1 | có trong schema và có dữ liệu | `world_part.power.skills[].does` | `when a keeper holds the Elder Cup and speaks the name of the Elder Well` (elder-thirty/world/power.json) |
| Cách có được (`acquired_by`) | Sư truyền, bí kíp, kỳ ngộ, truyền công | [86] [98] [193] | có trong schema và có dữ liệu | `world_part.power.skills[].acquired_by` | `years as a squire at Greyhallow, beside the young Ragnald` (elder-thirty/world/power.json) |
| Cái giá (`cost`) | Luyện hay dùng thì mất gì | [86] [98] [193] | có trong schema và có dữ liệu | `world_part.power.skills[].cost` | `the hurt or sickness passes into the keeper's own body and lies on her for three days` (elder-thirty/world/power.json) |
| Giới hạn: không làm được gì (`limits`) | Ràng buộc kiểu Sanderson | [752]; DX #10 | có trong schema và có dữ liệu | `world_part.power.skills[].limits[]` | `it cannot raise the dead` (elder-thirty/world/power.json) |
| Điểm yếu (`weakness`) | Chỗ kẻ thù khai thác được | [752]; DX #10 | có trong schema và có dữ liệu | `world_part.power.skills[].weakness[]` | `a keeper can feel by laying her palm on a hurt whether it is a death-hurt, but only by touch` (elder-thirty/world/power.json) |
| Lấy sức từ đâu (`source`) | Câu hỏi thứ hai của Sanderson | DX #11 | có trong schema và có dữ liệu | `world_part.power.skills[].source` | `the keeper's own body, and the water of the Elder Well` (elder-thirty/world/power.json) |
| Dùng được bao lâu (`duration`) | Thời lượng tác dụng | DX #11 | có trong schema và có dữ liệu | `world_part.power.skills[].duration` | `the healing is at once; the keeper bears the hurt three days` (elder-thirty/world/power.json) |
| Tương khắc (`counters`) | Môn nào chế môn nào | [86] [98] [519] [573] | có trong schema, chưa có dữ liệu | `world_part.power.skills[].counters[]` (rỗng ở cả hai thế giới) | — |
| Ai sở hữu (`owner_faction`) | Phái hay gia tộc giữ môn | [86] [98] [519] | có trong schema, chưa có dữ liệu | `world_part.power.skills[].owner_faction` (null ở cả hai thế giới) | — |
| Số tầng (`levels`) | Võ công có tầng; tầng không bắt buộc từ khi tách gói | [86] [519]; CH #1 | có trong schema, chưa có dữ liệu | `world_part.power.skills[].levels` (gói trung cổ không dùng) | — |
| Mỗi tầng làm được gì (`level_notes`) | Mô tả từng tầng để writer biết tầng hai khác tầng một | [573] [581] | có trong schema, chưa có dữ liệu | `world_part.power.skills[].level_notes` | — |
| Tên chiêu thức | Tên từng chiêu của một môn | [573]; HS 2.4 | chỉ bàn, chưa làm | không có trường | — |
| Luật 'mỗi tầng ít nhất một tháng' thành phép kiểm | Kiểm thời gian luyện giữa hai lần lên tầng | [573] [686] | chỉ bàn, chưa làm | chỉ là câu trong luật cứng của sample-wuxia | — |
| Truyền thừa: cách truyền và họ (`transmission.by/family`) | Sư truyền, gia truyền, bí kíp, làm cận vệ, Giáo hội | [752]; DX #15; CH #4, #5 | có trong schema và có dữ liệu | `world_part.power.skills[].transmission.by/family` | `squire` (elder-thirty/world/power.json) |
| Chỉ truyền cho người giữ chức (`restricted`) | Môn chỉ truyền cho chưởng môn hay con gái dòng giữ | DX #15 | có trong schema và có dữ liệu | `world_part.power.skills[].transmission.restricted` (code không đọc) | `only to a daughter of the keepers' line` (elder-thirty/world/power.json) |
| Bí kíp cho từng tầng (`manuals`) | Phải giữ bí kíp mới lên được tầng | DX #15 | có trong schema, chưa có dữ liệu | `world_part.power.skills[].transmission.manuals` | — |
| Luyện sai hoá điên (`deviation`) | Hậu quả luyện sai | DX #15 | có trong schema, chưa có dữ liệu | `world_part.power.skills[].transmission.deviation` | — |
| Binh khí cần cho môn (`weapon`) | Kiếm pháp phải cầm kiếm | [573] [581]; CH (việc C) | có trong schema và có dữ liệu | `world_part.power.skills[].weapon` + `items[].weapon_type` | `sword` (elder-thirty/world/power.json) |
| Vật phải giữ khi dùng (`needs_items`) | Thánh tích, chén... phải giữ lúc vào cảnh | [1972] (việc C) | có trong schema và có dữ liệu | `world_part.power.skills[].needs_items[]` | `i_cup` (elder-thirty/world/power.json) |
| Giới hạn số lần dùng (`uses`) | Mỗi N ngày dùng được K lần | CH #3 | có trong schema và có dữ liệu | `world_part.power.skills[].uses.times/per_days` | `30` (elder-thirty/world/power.json) |
| Trả giá mỗi lần dùng (`pay_each_use`, `cost_paid`) | Ghi giá đã trả trong chính cảnh dùng | CH #2, #23 | có trong schema và có dữ liệu | `skills[].pay_each_use` + `change` type `cost_paid` | `takes the dale child's lung-fever into her own body for three days` (elder-thirty/journey/stage-01.json) |
| Thước đo giá (`meters`, `cost_meter`) | Con số theo dõi được, ví dụ tuổi thọ còn lại | [1752] [1938] [1972]; CH câu hỏi 2 | có trong schema, chưa có dữ liệu | `world_part.power.meters[]`, `skills[].cost_meter`, `character.initial.meters` | — |
| Phép hợp đạo hay tà thuật (`magic.standing`) | Phép bị coi là tà thì xét khi Giáo hội thấy | CH #16 | có trong schema và có dữ liệu | `world_part.power.skills[].magic.standing` | `lawful` (elder-thirty/world/power.json) |
| Nguồn gốc phép (tự nhiên, hắc thuật, ơn trên, tiên) | Phân loại nguồn của phép trong gói trung cổ | CH mục 3 | chỉ bàn, chưa làm | chỉ ghi bằng chữ trong `kind`/`source` | — |
| Nghi thức cần cho phép (`magic.needs.rite`) | Phép cần làm nghi thức trong cảnh | README | có trong schema, chưa có dữ liệu | `world_part.power.skills[].magic.needs.rite` | — |
| Kiểu hệ thống sức mạnh rút từ tác giả | Tác giả dựng sức mạnh thế nào (tầng, giá, truyền thừa) | [193] mục 9 | chỉ bàn, chưa làm | chờ kho văn | — |
| Sức mạnh từng người theo chặng | Mỗi nhân vật đã học gì, đến đâu, ở mỗi chặng | [86] [92] [174] [193] | có trong schema và có dữ liệu | `character.initial.skills`; `change` type `power` chưa dùng ở hai thế giới | `1` (elder-thirty/characters/c_gerwin.json) |
| Lên tầng (`power`) | Sự kiện nhân vật đạt tầng mới | [174] [193] | có trong schema, chưa có dữ liệu | `change` type `power` (`who`, `skill`, `level`) | — |
| Thương tích (`injury`) | Vết thương thêm vào, chữa, ai gây | [86] [92] [174] | có trong schema và có dữ liệu | `change` type `injury` (`add`, `heal`, `by`) | `a broken head from a cudgel` (elder-thirty/journey/stage-01.json) |
| Thương tích lúc đầu (`initial.injuries`) | Vết thương mang từ trước chặng 1 | [193] (trạng thái ban đầu) | có trong code, chưa có trong schema | có trong dữ liệu và `state.py`, thiếu trong schema | `the poison laid in him a little each night since midwinter` (elder-thirty/characters/c_wulfric.json) |
| Bị yểm có điều kiện giải (`release`, `met`) | Trạng thái chỉ giải khi thoả điều kiện; cả độc có giải dược | CH #21 | có trong schema, chưa có dữ liệu | `change` injury `release`, `met` | — |
| Báo trước sức mạnh quyết định (`decisive`) | Sức mạnh quyết định cao trào phải được người đọc thấy trước | DX #12; CH #7 | có trong schema và có dữ liệu | `stage.scenes[].uses_skills[].decisive` | `true` (elder-thirty/journey/stage-03.json) |
| Báo trước bằng lời đồn (`rumour`) | Lời đồn về sức mạnh cũng tính là báo trước | CH #7 | có trong schema và có dữ liệu | `change` type `rumour` | `the keeper of the Elder Well heals with the Elder Cup what no leech can mend, but only once in thirty days` (elder-thirty/journey/stage-01.json) |

## 4. Vật phẩm

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Sổ vật phẩm (`items`) | Binh khí, bảo vật, ai đang giữ | [111] [174] [193] [519] | có trong schema và có dữ liệu | `world_part.items[].name/kind` | `the Elder Cup` (elder-thirty/world/items.json) |
| Chi tiết nhận dạng (`detail`) | Một chi tiết để nhận ra vật | [581] | có trong schema và có dữ liệu | `world_part.items[].detail` | `a plain long sword in a scabbard of worn red leather` (elder-thirty/world/items.json) |
| Binh khí trong sổ (`weapon_type`) | Loại binh khí của vật | [573] [581] | có trong schema và có dữ liệu | `world_part.items[].weapon_type` | `sword` (elder-thirty/world/items.json) |
| Người giữ (`holder`) | Vật đang ở tay ai lúc đầu | [111] [519] | có trong schema và có dữ liệu | `world_part.items[].holder` | `c_ermyn` (elder-thirty/world/items.json) |
| Vật đổi chủ (`item`) | Sự kiện chuyển vật, có cờ bị lấy đi | [174] [193] | có trong schema và có dữ liệu | `change` type `item` (`to`, `taken`) | `c_ragnald` (elder-thirty/journey/stage-01.json) |
| Vật mất hoặc bị huỷ (`item_lost`) | Vật bị huỷ, đánh mất hay bỏ lại | SCH S5 | có trong schema, chưa có dữ liệu | `change` type `item_lost` (`how`, `where`) | — |
| Dùng vật trong cảnh (`uses_items`) | Ai dùng vật gì; phải đang giữ | [519] | có trong schema và có dữ liệu | `stage.scenes[].uses_items[]` | `i_cup` (elder-thirty/journey/stage-01.json) |
| Vật tin (`token`) | Vật trao trong lời thề phục vụ quý bà | CH #22 | có trong schema, chưa có dữ liệu | `change` oath `token` | — |

## 5. Bí mật, hiểu biết và tiền sử

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Bí mật (`secrets`) | Sự thật mà một số nhân vật chưa biết | [86] [92] [519] | có trong schema và có dữ liệu | `world_part.secrets[].id/text` | `Ermyn's mother Wynna did not run off with a pedlar` (elder-thirty/world/secrets.json) |
| Bí mật chỉ có từ cảnh nào (`from_scene`) | Bí mật không được nhắc trước khi việc xảy ra | [573] [581] [686] | có trong schema, chưa có dữ liệu | `world_part.secrets[].from_scene` | — |
| Ma trận hiểu biết (biết / nghi / không biết) | Nhân vật với bí mật | [92] [98] [174] [193] | có trong schema và có dữ liệu | `character.initial.knows` + `change` type `knowledge` (`to`) | `knows` (elder-thirty/characters/c_gerwin.json) |
| Cách biết (`how`, `from`) | Tự thấy, nghe kể, suy ra, nghe lỏm; nghe từ ai | [752]; DX #1 | có trong schema và có dữ liệu | `change` knowledge `how`, `from` | `inferred` (elder-thirty/journey/stage-02.json) |
| Niềm tin sai (`false_belief`) | Nhân vật tin sai điều gì; tự mất khi biết sự thật | [752]; DX #1; [1122] | có trong schema và có dữ liệu | `change` type `false_belief` (`holds`, `about`, `how`, `drop`) | `the keeper let Lord Hulmar die at the Elder Well out of spite` (elder-thirty/journey/stage-01.json) |
| Người đọc là một người biết (`reveal`) | Điều đã tiết lộ cho người đọc; người đọc biết mà nhân vật chưa | DX #2; [1112] [1122] | có trong schema và có dữ liệu | `change` type `reveal` | `s_wynna` (elder-thirty/journey/stage-01.json) |
| Bí ẩn: điều người đọc chưa khẳng định cũng chưa phủ định | Định nghĩa bí ẩn theo lý thuyết fabula | [821]; DX #2 | chỉ bàn, chưa làm | không có trường riêng; chỉ suy từ `reveal` và câu hỏi mở | — |
| Bí mật đang dùng trong cảnh (`secrets_in_play`) | Bí mật liên quan đến cảnh | [400] | có trong schema, chưa có dữ liệu | `stage.scenes[].secrets_in_play[]` | — |
| Hành động theo bí mật (`acts_on_secrets`) | Ai hành động theo bí mật nào; phải biết hoặc nghi | [92] [193] | có trong schema, chưa có dữ liệu | `stage.scenes[].acts_on_secrets[]` | — |
| Dự định lộ bí mật ở chặng nào | Kế hoạch tiết lộ | [573] | chỉ bàn, chưa làm | không có trường | — |
| Danh tính bị che (`known_as`, `identity_secret`) | Tên đang được gọi khác tên thật | CH #20 | có trong schema, chưa có dữ liệu | `character.initial.known_as`, `character.identity_secret`, `change` type `known_as` | — |
| Tiền sử (`prehistory`) | Việc xảy ra trước chặng 1, ai liên quan, bí mật nào | [180] [193] [573] [581] | có trong schema và có dữ liệu | `world_part.prehistory[].when/text/involves/secret` | `nineteen years before the tale, when Ermyn was a babe` (elder-thirty/world/prehistory.json) |
| Mốc tuổi và ngày chốt sớm | Chốt sớm vài mốc tuổi, ngày tháng | [180] [193] | có trong schema và có dữ liệu | `character.age_at_start` + `prehistory.when` | `20` (elder-thirty/characters/c_ermyn.json) |
| Câu hỏi còn mở (`question`, `answer`) | Điều truyện chưa trả lời | [180] [193] | có trong schema và có dữ liệu | `change` type `question`/`answer` | `Can Gerwin, unarmed and hurt, win Ermyn back from Greyhallow?` (elder-thirty/journey/stage-02.json) |
| Sổ cài cắm (`plant`, `payoff`) | Chi tiết gieo ở đâu, trả ở đâu | [111] [174] [193] | có trong schema và có dữ liệu | `change` type `plant`/`payoff` | `thirty notches cut in the door-post of the keepers' house, one to be pared away each morning` (elder-thirty/journey/stage-01.json) |
| Trạng thái mạch dở (`development`) | Mạch mở, đã tiến, bị chặn, đã giải quyết; gộp tuyến, cài cắm, câu hỏi | [752]; DX #4; [1112] | có trong schema, chưa có dữ liệu | `change` type `development` | — |
| Sự thật có thời hạn hiệu lực / tra lịch sử | Điều này đúng từ cảnh nào đến cảnh nào | [752]; DX #8 | có trong code, chưa có trong schema | lệnh `memory.py history` (tính từ chạy lại) | — |
| Nhánh giả định | Các diễn biến có thể xảy ra | [752]; DX #7 | bỏ | bằng chứng yếu: bỏ đi chỉ giảm 1,50 điểm | — |

## 6. Luật cứng

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Luật cứng (`hard_rules`) | Điều không bao giờ xảy ra trong thế giới | [111] [174] [193] | có trong schema và có dữ liệu | `world_part.hard_rules[].text` | `The Cup heals once in thirty days, and no more.` (elder-thirty/world/rules.json) |
| Kiểm luật cứng bằng code | Biến luật thành phép kiểm thay vì chỉ in | [111] [400] [519] | có trong schema và có dữ liệu (làm 2026-12-17) | `world_part.hard_rules[].check` → `$defs/rule_check`; code `authormem/hard_rules.py`, lỗi `HARD_RULE` | `{"kind": "skill_limit", "skill": "k_cup", "times": 1, "per_days": 30, "per": "world"}` (elder-thirty/world/rules.json) |

## 7. Nhân vật

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Tên và mã (`name`, `id`) | Danh tính nhân vật | [193] | có trong schema và có dữ liệu | `character.name/id` | `Ermyn` (elder-thirty/characters/c_ermyn.json) |
| Tuổi ở chặng 1 (`age_at_start`) | Tuổi lúc mở truyện; tuổi sau tính tự động | [193] [519] | có trong schema và có dữ liệu | `character.age_at_start` | `20` (elder-thirty/characters/c_ermyn.json) |
| Thế lực của nhân vật (`faction`) | Nhân vật thuộc phe nào | [193] | có trong schema và có dữ liệu | `character.faction` | `f_well` (elder-thirty/characters/c_ermyn.json) |
| Vai trong truyện (`role`) | Nhân vật là ai trong truyện | [193] | có trong schema và có dữ liệu | `character.role` | `the young keeper of the Elder Well` (elder-thirty/characters/c_ermyn.json) |
| Giới tính (`gender`) | Cần để chọn đại từ | [573] [581] | có trong schema và có dữ liệu | `character.gender` | `female` (elder-thirty/characters/c_ermyn.json) |
| Đại từ người kể dùng (`pronoun`) | Hắn, y, nàng, she... | [581] | có trong schema và có dữ liệu | `character.pronoun` | `she` (elder-thirty/characters/c_ermyn.json) |
| Họ, nhà (`house`) | Dòng họ riêng, không suy từ chữ đầu tên | CH #4 | có trong schema và có dữ liệu | `character.house` | `the keepers of the Elder Well` (elder-thirty/characters/c_ermyn.json) |
| Tước vị (`title`) | Hiệp sĩ, lãnh chúa; do người khác phong | CH #6 | có trong schema và có dữ liệu | `character.title` | `knight` (elder-thirty/characters/c_gerwin.json) |
| Phong tước, tước tước (`title` change) | Sự kiện đổi tước | CH #6 | có trong schema, chưa có dữ liệu | `change` type `title` | — |
| Muốn gì (`want`) | Bắt buộc; phải thể hiện qua hành động | [86] [98] [180] [193] | có trong schema và có dữ liệu | `character.want` | `to come home to the well alive with Gerwin, and to owe Greyhallow nothing` (elder-thirty/characters/c_ermyn.json) |
| Vết thương và nỗi sợ (`wound`) | Điều kéo nhân vật lại | [86] [98] [193] | có trong schema và có dữ liệu | `character.wound` | `her mother Wynna was cheated to her death at Greyhallow` (elder-thirty/characters/c_ermyn.json) |
| Giọng nói: cách nói (`voice.register`) | Nói dài hay ngắn, kiểu câu | [111] [174] [193] | có trong schema và có dữ liệu | `character.voice.register` | `quick and plain, asks straight questions` (elder-thirty/characters/c_ermyn.json) |
| Câu cửa miệng (`catchphrase`) | Câu nhân vật hay nói | [111] [193] | có trong schema và có dữ liệu | `character.voice.catchphrase` | `On my faith` (elder-thirty/characters/c_gerwin.json) |
| Cách xưng hô với từng người (`address`) | Gọi từng người là gì | [111] [174] [193] | có trong schema và có dữ liệu | `character.voice.address` | `Master Odric` (elder-thirty/characters/c_gerwin.json) |
| Nhân vật không nói (`speaks`) | `false` thì không có lời thoại (con chó Fell) | SCH (make_schema.py) | có trong schema và có dữ liệu | `character.speaks` | `false` (elder-thirty/characters/c_fell.json) |
| Được làm điểm nhìn (`can_be_pov`) | Có được kể qua mắt người này không | [193] | có trong schema và có dữ liệu | `character.can_be_pov` | `true` (elder-thirty/characters/c_ermyn.json) |
| Trạng thái ban đầu: nơi ở (`initial.place`) | Nhân vật ở đâu lúc mở truyện | [174] [193] | có trong schema và có dữ liệu | `character.initial.place` | `p_elderwell` (elder-thirty/characters/c_ermyn.json) |
| Ngoại hình (`look`: build, face, marks, dress) | Dáng, mặt, dấu vết, ăn mặc | [519] [526] [686] | có trong schema và có dữ liệu | `character.look.*` | `a small white scar on the palm of her right hand` (elder-thirty/characters/c_ermyn.json) |
| Thói quen (`look.habit`) | Tật riêng | [519] [686] | có trong schema và có dữ liệu | `character.look.habit` | `rubs her thumb across the scar on her palm when she is thinking` (elder-thirty/characters/c_ermyn.json) |
| Đổi ngoại hình (`look` change) | Sẹo lành, áo rách theo truyện | [686] | có trong schema và có dữ liệu | `change` type `look` (`key`, `value`) | `fair hair like flax, great dark eyes, and colour in his cheeks again` (elder-thirty/journey/stage-03.json) |
| Cung phát triển (`arc`) | Niềm tin lúc đầu và lúc cuối | [519] [686] | có trong schema và có dữ liệu | `character.arc.start/end` | `Greyhallow took my mother's life; it shall never have a gift of mine` (elder-thirty/characters/c_ermyn.json) |
| Đổi niềm tin (`belief`) | Sự kiện đổi niềm tin trên cung | [686] | có trong schema và có dữ liệu | `change` type `belief` | `the child of Greyhallow is no enemy of mine` (elder-thirty/journey/stage-03.json) |
| Danh tiếng và bản chất nhân vật (`standing`) | Tiếng bên ngoài khác con người thật | DX #16; [1122] | có trong schema và có dữ liệu | `character.standing.reputation/truth` | `the keeper of Elderwell, whom Greyhallow says let Lord Hulmar die` (elder-thirty/characters/c_ermyn.json) |
| Sống chết (`status`) | Người chết không có mặt trong cảnh | [519] | có trong schema và có dữ liệu | `change` type `status` (`to: dead`) | `dead` (elder-thirty/journey/stage-03.json) |
| Quá khứ riêng | Lý lịch riêng của từng nhân vật | [573] | chỉ bàn, chưa làm | chỉ có `prehistory.involves` | — |
| Ký ức mang theo (`memory`, `recalls`) | Hình ảnh cụ thể để cảnh sau gợi lại | [92] [98] [174] [193] | có trong schema, chưa có dữ liệu | `change` type `memory`; `stage.scenes[].recalls[]` | — |
| Ký ức lúc đầu (`initial.memories`) | Ký ức có từ trước chặng 1 | [92] | có trong code, chưa có trong schema | `state.py` đọc `initial.memories`; schema không có | — |

## 8. Quan hệ và tình cảm (ma trận quan hệ)

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Ma trận quan hệ có chiều (A→B khác B→A) | Hàng nghĩ gì về cột | [92] [98] [193] | có trong schema và có dữ liệu | `character.initial.relations.<mã>` + `change` type `relation` (`from`, `to`, `set`) | `enemy at the door` (elder-thirty/journey/stage-01.json) |
| Loại quan hệ (`type`) | Sư đồ, kết nghĩa, tình yêu, thù, chủ tớ | [86] [92] | có trong schema và có dữ liệu | `character.initial.relations.<mã>.type` | `plighted, he the warden of her well` (elder-thirty/characters/c_ermyn.json) |
| Tình cảm hiện tại (`feeling`) | Một hai từ kèm mức độ | [92] [193] | có trong schema và có dữ liệu | `character.initial.relations.<mã>.feeling` | `love` (elder-thirty/characters/c_ermyn.json) |
| Thang điểm tình cảm (−3 đến +3) | So được mức độ giữa hai thời điểm | [573] [686] | chỉ bàn, chưa làm | tình cảm là chữ tự do | — |
| Sổ ân, nợ (`add_debt`, `settle_debt`) | Ai nợ ai điều gì, đã trả chưa | [86] [92] [98] | có trong schema, chưa có dữ liệu | `change` relation `add_debt`/`settle_debt` | — |
| Mang thù hai chiều (`add_grudge`, `settle_grudge`) | Báo ân đi cùng báo thù | [752]; DX #14 | có trong schema, chưa có dữ liệu | `change` relation `add_grudge` (`text`, `for`) | — |
| Báo thù cho ai (`for`) | self, family, friend, justice; gói thêm school / lord, house, church | DX #14; CH #11 | có trong schema, chưa có dữ liệu | `change` relation `add_grudge.for` | — |
| Điều đang giấu (`hiding`) | Thứ người này không cho người kia biết | [86] [92] [98] | có trong schema, chưa có dữ liệu | `character.initial.relations.<mã>.hiding` | — |
| Vật cản (`obstacle`) | Môn quy, thù nhà, lời thề ngăn hai người | [86] [92] [98] | có trong code, chưa có trong schema | `state.py`/`card.py` đọc `obstacle` trong `relation.set`; schema để `set` không định kiểu | — |
| Hệ thống tình cảm theo chặng | Quan hệ đang ở mức nào tại mỗi chặng | [86] [92] | có trong code, chưa có trong schema | tính bằng chạy lại thay đổi (`state.py`), không lưu | — |

## 9. Hành trình và tuyến truyện

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Ba tầng hành trình → chặng → cảnh | Dàn ý ba tầng theo DOC | [180] [193] [201]; KBS | có trong schema và có dữ liệu | `journey`, `stage`, `stage.scenes[]` | `s1-1` (elder-thirty/journey/stage-01.json) |
| Câu hỏi chủ đề của hành trình (`theme`) | Hành trình trỏ tới chủ đề | [193] | có trong schema và có dữ liệu | `journey.theme` | `t_owed` (elder-thirty/journey/journey.json) |
| Điểm đầu (`start`) | Tình thế mở truyện | [193] | có trong schema và có dữ liệu | `journey.start` | `The spring after Hulmar's death, Ermyn keeps the Elder Well with Gerwin as her plighted warden` (elder-thirty/journey/journey.json) |
| Điểm cuối (`end`) | Tình thế kết truyện | [193] [573] | có trong schema và có dữ liệu | `journey.end` | `On the thirtieth morning Ermyn names Odric as the poisoner before the hall of Greyhallow` (elder-thirty/journey/journey.json) |
| Truyện đã kết (`complete`) | Bật các cảnh báo cuối truyện | [1112] [1122] | có trong schema và có dữ liệu | `journey.complete` | `true` (elder-thirty/journey/journey.json) |
| Chặng: nơi (`place`) | Chặng diễn ra ở đâu | [92] [193] | có trong schema và có dữ liệu | `stage.place` | `p_elderwell` (elder-thirty/journey/stage-01.json) |
| Chặng: thử thách (`trial`) | Thử thách của chặng | [92] [193] | có trong schema và có dữ liệu | `stage.trial` | `Keep the keeper and the spent Cup safe at the well while the borrowed fever lies on her` (elder-thirty/journey/stage-01.json) |
| Chặng: được (`gained`) | Nhân vật được gì | [92] [193] | có trong schema và có dữ liệu | `stage.gained` (code không đọc) | `nothing but a count of thirty days` (elder-thirty/journey/stage-01.json) |
| Chặng: mất (`lost`) | Nhân vật mất gì | [92] [193] | có trong schema và có dữ liệu | `stage.lost` (code không đọc) | `Ermyn, the Elder Cup and Gerwin's sword, carried off to Greyhallow by night` (elder-thirty/journey/stage-01.json) |
| Chặng: nhận ra (`realised`) | Điều nhân vật hiểu ra | [92] [193] | có trong schema và có dữ liệu | `stage.realised` | `Greyhallow has not forgotten Hulmar, and its new lord means to take what he wants` (elder-thirty/journey/stage-01.json) |
| Chặng: được mất gì nếu thua (`stakes`) | Mức thử thách | [111] [193] | có trong schema và có dữ liệu | `stage.stakes` | `Ermyn's freedom and life, and Gerwin's` (elder-thirty/journey/stage-01.json) |
| Mức thử thách tăng dần (`stakes_level`) | Số để kiểm thử thách không nhẹ dần | [180] [193] [573] | có trong schema và có dữ liệu | `stage.stakes_level` | `1` (elder-thirty/journey/stage-01.json) |
| Sườn hành trình rút từ tác giả | Các chặng quen thuộc: mất mát, kỳ ngộ, phản bội, chọn lựa cuối | [92] [98] [174] [193] | chỉ bàn, chưa làm | chờ kho văn | — |
| Chương (`chapters`) | Tên chương, các cảnh, chương kết bằng gì | [519] [526] [686] | có trong schema và có dữ liệu | `chapters.chapters[].title/scenes/ends_on` | `The Taking at the Well` (elder-thirty/journey/chapters.json) |
| Lý do chia chương (`split_reason`) | Vì sao cắt cảnh vào chương này | SCH (suy từ thế giới) | có trong schema và có dữ liệu | `chapters.chapters[].split_reason` | `s1-1 is the healing of the dale child by day at the well` (elder-thirty/journey/chapters.json) |
| Tuyến truyện (`threads`) | Tên tuyến và câu hỏi của tuyến | [519] [526] [686] | có trong schema và có dữ liệu | `threads.threads[].name/question` | `Who is killing the boy Wulfric, and will he live?` (elder-thirty/journey/threads.json) |
| Cảnh thuộc tuyến nào, khép tuyến (`thread`, `thread_resolves`) | Mỗi cảnh ghi tuyến; cảnh khép tuyến | [686]; DX #4 | có trong schema và có dữ liệu | `stage.scenes[].thread/thread_resolves` | `th_well` (elder-thirty/journey/stage-01.json) |
| Thứ tự kể khác thứ tự xảy ra (`told_as`) | Hồi tưởng, kể trước; fabula và syuzhet | [752]; DX #3; [1122] | có trong code, chưa có trong schema | `checks.py`, `card.py` đọc `told_as`; schema không có | — |
| Độ dài mong muốn của cảnh | Cảnh dài bao nhiêu chữ | [573] | có trong code, chưa có trong schema | chỉ có `--length` của thẻ train (`train_card.py`); không có trường trong memory | — |

## 10. Cảnh

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Nơi và chỗ cụ thể của cảnh (`place`, `spot`) | Cảnh ở địa điểm nào, chỗ nào | [193] [581] | có trong schema và có dữ liệu | `stage.scenes[].place/spot` | `sp_well` (elder-thirty/journey/stage-01.json) |
| Ai có mặt (`present`, tối đa 5) | Danh sách người có mặt | [193] [201]; KBS | có trong schema và có dữ liệu | `stage.scenes[].present[]` | `c_ermyn` (elder-thirty/journey/stage-01.json) |
| Kể qua mắt ai (`pov`) | Nhân vật điểm nhìn của cảnh | [111] [193] | có trong schema và có dữ liệu | `stage.scenes[].pov` | `c_ermyn` (elder-thirty/journey/stage-01.json) |
| Vài ý nghĩ chính của nhân vật điểm nhìn | Chỉ chọn vài ý nghĩ cốt lõi trong đầu người kể | [752] (`fof-m2-03`) | chỉ bàn, chưa làm | không có trường; chỉ có `mood` | — |
| Tóm tắt cảnh (`summary`) | Một đoạn tóm cảnh | [519] | có trong schema và có dữ liệu | `stage.scenes[].summary` | `On a spring afternoon a dale-wife carries her son` (elder-thirty/journey/stage-01.json) |
| Ghi chú chủ đề của cảnh (`theme_note`) | Chủ đề hiện ra thế nào trong cảnh | [86] [193] | có trong schema và có dữ liệu | `stage.scenes[].theme_note` | `the price of the Cup is paid in full before the reader sees anyone demand it` (elder-thirty/journey/stage-01.json) |
| Danh sách sự kiện (`events`) | Cảnh là chuỗi sự kiện kèm thay đổi | [174] [193] [201] | có trong schema và có dữ liệu | `stage.scenes[].events[].id/text/changes` | `On a mild spring afternoon a dale-wife from Holmdale toils up from the high road` (elder-thirty/journey/stage-01.json) |
| Sự kiện then chốt (`key`) | Bản viết thiếu nó thì không được chọn | README (2026-12-15) | có trong schema và có dữ liệu | `stage.scenes[].events[].key` | `true` (elder-thirty/journey/stage-01.json) |
| Tâm trạng vào và ra (`mood`) | Mỗi người vào cảnh và ra cảnh với tâm trạng gì | [519] [686] | có trong schema và có dữ liệu | `stage.scenes[].mood.<mã>.in/out` | `steady and tender with the sick child` (elder-thirty/journey/stage-01.json) |
| Giá trị xoay trong cảnh (`value`) | Một giá trị đổi dấu từ + sang − hay ngược lại | [752]; DX #9 | có trong schema và có dữ liệu | `stage.scenes[].value.name/in/out` | `the safety of the well` (elder-thirty/journey/stage-01.json) |
| Nối giá trị xoay với chủ đề | Mỗi lần xoay chứng minh chủ đề hay phản chủ đề | [752]; DX #9 | bỏ | trang của McKee không nói vậy; ý lấy từ bản tóm tắt nên bỏ | — |
| Nhân vật phụ vô danh (`extras`) | Nhóm, số người, phe, kết cục | [519] [686] | có trong schema và có dữ liệu | `stage.scenes[].extras[].label/count/faction/fate` | `a dale-wife of Holmdale and her small son` (elder-thirty/journey/stage-01.json) |
| Vì sao người phe có mặt không ra tay (`holds_back`) | Giải thích cho người không tên đứng yên | SCH (2026-12-16); cảnh báo THREAT_IDLE | có trong schema và có dữ liệu | `stage.scenes[].extras[].holds_back` | `he loved Gerwin as a foundling boy` (elder-thirty/journey/stage-02.json) |
| Cảnh có đánh nhau (`fight`) | Cờ cho luật kiêng ngày lễ | CH #17 | có trong schema và có dữ liệu | `stage.scenes[].fight` | `true` (elder-thirty/journey/stage-01.json) |
| Dùng sức mạnh trong cảnh (`uses_skills`) | Ai dùng môn nào; phải đã học | [86] [519] | có trong schema và có dữ liệu | `stage.scenes[].uses_skills[].who/skill` | `k_cup` (elder-thirty/journey/stage-01.json) |
| Kịch bản theo beat (`script`) | Dòng hành động, thoại, lời dẫn, chuyển cảnh, trỏ về sự kiện | SCH S4 | có trong schema và có dữ liệu | `$defs.script_line` qua `stage.scenes[].script[]` | `transition` (elder-thirty/journey/stage-01.json) |
| Người nói trong kịch bản (`script.speaker`) | Ai nói dòng thoại | SCH S4 | có trong schema và có dữ liệu | `script_line.speaker` | `c_ermyn` (elder-thirty/journey/stage-01.json) |
| Trạng thái duyệt của cảnh (`status`) | Cảnh đã duyệt mới được cắt thẻ | [180] [193] [400] | có trong schema, chưa có dữ liệu | `stage.scenes[].status` (hai thế giới ghi 'not reviewed' trong `meta.name`) | — |

## 11. Chủ đề

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Câu hỏi chủ đề (`themes.question`) | Câu hỏi mà truyện đặt ra | [86] [98] [193] | có trong schema và có dữ liệu | `world_part.themes[].question` | `Can a debt of blood between two houses be paid in mercy instead of blood?` (elder-thirty/world/themes.json) |
| Chủ đề hiện ra trong sức mạnh (`in_power`) | Sức mạnh va vào chủ đề ở đâu | [86] [98] | có trong schema và có dữ liệu | `world_part.themes[].in_power` (code không đọc) | `the Cup heals once in thirty days, and the keeper must choose where its one healing goes` (elder-thirty/world/themes.json) |
| Chủ đề hiện ra trong tình cảm (`in_relations`) | Tình cảm va vào chủ đề ở đâu | [86] [98] | có trong schema và có dữ liệu | `world_part.themes[].in_relations` (code không đọc) | `Ragnald demands a life from the well for his uncle's` (elder-thirty/world/themes.json) |
| Chủ đề rút từ lựa chọn và kết cục quen thuộc của tác giả | Tác giả hay để nhân vật chọn giữa hai điều gì | [86] [98] | chỉ bàn, chưa làm | chờ kho văn | — |
| Chủ đề phụ | Các chủ đề nhỏ bên cạnh chủ đề chính | [573] | chỉ bàn, chưa làm | chỉ có một mục trong `themes` | — |
| Hình ảnh lặp lại (motif) | Chuông gió, tuyết, sương lặp lại qua truyện | [573]; HS 2.5 | có trong schema và có dữ liệu (làm 2026-12-22, chỉ gói faery) | `world/realms.json` `motifs[]` | — |

## 12. Lối kể, khuôn dựng cảnh, hồ sơ tác giả

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Lối kể (`narrative_style`) | Ngôi kể, giọng chung (bản tạm) | [111] [174] [193] | có trong schema và có dữ liệu | `world_part.narrative_style` | `Third person, close to one person in each scene.` (elder-thirty/world/rules.json) |
| Khuôn dựng cảnh (`scene_patterns`) | Cách tác giả mở cảnh, dựng trận đánh, kết chương | [111] [174] [193] [519] | có trong schema và có dữ liệu (làm 2026-12-22) | `world_part.scene_patterns[]` nối tới `authors/<mã>/patterns.json`; code `authormem/authors.py`, lỗi `PATTERN`, cảnh báo `AUTHOR_NAME` | `{"author": "dunsany", "pattern": "thing_speaks"}` (weaver-wending/world/rules.json) |
| Kỹ thuật chung có nguồn nghiên cứu, và soi độ giàu | Khuôn dùng chung cho nhiều nhà văn; các lựa chọn khiến truyện người viết khác truyện máy viết | — | có trong code (làm 2026-12-22, bản nháp) | `authors/craft/patterns.json`, `authors/craft/choices.json`, `authormem/craft.py`; lệnh `memory.py craft` | `feeling_named_plainly` |
| Hồ sơ tác giả (`authors/<mã>/profile.json`) | Ghi tác giả viết thế nào, mỗi mục có nguồn | [1710] [1731]; HS mục 1–2 | làm một phần (2026-12-22) | `authors/dunsany/profile.json`: số đo lối kể và tên riêng, bản nháp; code mới chỉ đọc tên | — |
| Khuôn tên theo loại tên | Người, ngoại hiệu, địa danh, môn phái, chiêu thức, vật báu: số âm tiết, thành phần, lớp nghĩa, ai có tên | HS 2.1 | chỉ bàn, chưa làm | chưa có | — |
| Ngôi kể và khoảng cách | Ngôi ba bám một người hay người kể chen lời bình | [111]; HS 2.2 | chỉ bàn, chưa làm | chỉ có câu tạm trong `narrative_style` | — |
| Nhịp câu | Phân bố độ dài câu, tách cảnh đánh và cảnh tả | HS 2.2 | chỉ bàn, chưa làm | `measure.py` đếm được trên văn, chưa có trường hồ sơ | — |
| Tỉ lệ lời thoại và thói quen lời thoại | Bao nhiêu phần là thoại, động từ dẫn, cách mở thoại | HS 2.2 | chỉ bàn, chưa làm | `measure.py` đếm được, chưa có trường hồ sơ | — |
| Từ chức năng (Delta) | Tần suất vài trăm từ hay gặp, dùng đo giọng | HS 2.2, 4.2 | chỉ bàn, chưa làm | `measure.py compare` đo được, chưa gắn vào hồ sơ | — |
| Khuôn dựng cảnh chi tiết | Mở bằng gì, kết bằng gì, độ dài cảnh, số cảnh mỗi chương, kể trận đánh, chuyển cảnh, chỗ đặt bí mật | HS 2.3 | chỉ bàn, chưa làm | chưa có | — |
| Quy ước thể loại theo cách tác giả dùng (`often/rare/never`) | Tác giả dùng tên chiêu, ân oán, lời thề... nhiều hay ít | HS 2.4 | chỉ bàn, chưa làm | chưa có | — |
| Dấu hiệu giọng (tần suất, trần, ngữ cảnh) | Cụm từ ruột, so sánh, câu cảm thán, lời bình xen | HS 2.5 | chỉ bàn, chưa làm | chưa có | — |
| Lớp genre / author / work / unsure / translation | Mục là của thể loại, tác giả, một cuốn, chưa chắc, hay người dịch | HS 4.2, 7 | chỉ bàn, chưa làm | chưa có | — |
| Sổ tác phẩm (`corpus/works.json`) | Mỗi cuốn: tác giả, ngôn ngữ, người dịch, bản in, số chữ, cách chia đoạn | HS mục 3 | chỉ bàn, chưa làm | chưa có | — |
| Lớp thể loại (`genres/<thể loại>/baseline.json`) | Điều chung của nhiều tác giả cùng thể loại | HS mục 1 | chỉ bàn, chưa làm | chưa có | — |
| Thẻ in hai khối 'Giọng tác giả' và 'Quy ước thể loại' | Không trộn hai giọng; mỗi thế giới theo một tác giả | HS 4.2 bước 4 | chỉ bàn, chưa làm | chưa có | — |
| Tham chiếu mục hồ sơ (`style_refs`) | Cảnh hay luật trỏ về mục hồ sơ bằng mã | HS mục 3 | chỉ bàn, chưa làm | chưa có | — |
| Ổn định qua người dịch (`stable_across_translators`) | Mục giữ nguyên qua hai người dịch thì là của tác giả | HS mục 7 | chỉ bàn, chưa làm | chưa có | — |
| Truy nguồn về đoạn văn gốc (`source`) | Mỗi mục rút từ tác phẩm giữ câu trích làm bằng chứng | [752]; DX #5; HS mục 3 | có trong code, chưa có trong schema | `loader.py` đếm mục có `source: {work, where, quote}`; schema không có; chưa có dữ liệu | — |
| Gói ngôn ngữ | Luật 'tôi' và lặp theo tiếng là của tiếng Việt, cần gói riêng cho ngôn ngữ khác | README (giới hạn) | chỉ bàn, chưa làm | chưa có | — |

## 13. Hình ảnh (visual)

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Phong cách hình: bảng màu (`palette`) | Các màu chủ đạo | SCH S3 | có trong schema và có dữ liệu | `$defs.visual_style.palette[]` | `wet spring green` (elder-thirty/visual/style.json) |
| Phong cách hình: giọng (`tone`) | Không khí chung của hình | SCH S3 | có trong schema và có dữ liệu | `visual_style.tone` | `an earnest, tender high-fantasy tale` (elder-thirty/visual/style.json) |
| Chất liệu (`materials`) | Vật liệu thấy trong hình | SCH S3 | có trong schema và có dữ liệu | `visual_style.materials` | `grey field-stone, turf roof` (elder-thirty/visual/style.json) |
| Cảm giác ống kính (`lens_feel`) | Ống kính quen dùng | SCH S3 | có trong schema và có dữ liệu | `visual_style.lens_feel` | `normal to long lens for faces with shallow focus` (elder-thirty/visual/style.json) |
| Tham chiếu và điều tránh (`references`, `avoid`) | Gợi ý nguồn và những thứ không được có | SCH S3 | có trong schema và có dữ liệu | `visual_style.references/avoid` | `glowing or sparkling magic; gore; modern objects` (elder-thirty/visual/style.json) |
| Danh sách cảnh quay (`shot`) | Cỡ, góc, chuyển động, thời lượng, hành động, beat, thực thể | SCH S3 | có trong schema và có dữ liệu | `$defs.shot` (size, angle, movement, duration_s, action, beats, entities) | `extreme_wide` (elder-thirty/visual/shots-01.json) |
| Lời thoại trong cảnh quay (`shot.dialogue`) | Ai nói gì trong shot | SCH S3 | có trong schema và có dữ liệu | `shot.dialogue[]` | `Give him here, goodwife, and say it plainly: since when has he burned so?` (elder-thirty/visual/shots-01.json) |
| Lý do tách shot và nối với shot trước | `split_reason`, `continuity_from_prev` | SCH S3 | có trong schema và có dữ liệu | `shot.split_reason/continuity_from_prev` | `Cut from the empty wide; same clearing and light` (elder-thirty/visual/shots-01.json) |
| Khung hình chính (`keyframe`) | Bố cục: thực thể, vùng, chiều sâu, tỉ lệ, hướng, đang làm gì | SCH S10 | có trong schema và có dữ liệu | `$defs.keyframe.composition[]` | `midground` (elder-thirty/visual/keyframes-01.json) |
| Ánh sáng, màu, tâm trạng, mô tả của khung | `light`, `colour`, `mood`, `description` | SCH S10 | có trong schema và có dữ liệu | `keyframe.light/colour/mood/description` | `mild, washed, quietly expectant` (elder-thirty/visual/keyframes-01.json) |
| Trạng thái cắt từ chạy lại (`keyframe.state`) | Phần trạng thái của khung do code điền, không do model viết | SCH S10 | có trong schema, chưa có dữ liệu | `keyframe.state` (đang là `{}`) | — |
| Thiết kế cảnh: bối cảnh và đạo cụ (`set`, `props`) | Bối cảnh dựng và đạo cụ | SCH; skill cinematic-checklist | có trong schema và có dữ liệu | `$defs.scene_design.set/props` | `the Elder Cup (dark elder-wood, silver-bound rim)` (elder-thirty/visual/cine-01.json) |
| Thời tiết và không khí âm thanh (`weather`, `ambience`) | Thời tiết, tiếng nền | SCH | có trong schema và có dữ liệu | `scene_design.weather/ambience` | `the spring talking to itself, thrushes after the shower` (elder-thirty/visual/cine-01.json) |
| Nhạc và chỉnh màu (`music`, `grade`) | Nhạc của cảnh, tông màu | SCH | có trong schema và có dữ liệu | `scene_design.music/grade` | `none - silence` (elder-thirty/visual/cine-01.json) |
| Trang phục theo cảnh (`costume`) | Mỗi người mặc gì trong cảnh | SCH | có trong schema và có dữ liệu | `scene_design.costume.<mã>` | `a green kirtle kilted up for work, bare feet in the wet grass` (elder-thirty/visual/cine-01.json) |
| Ống kính từng shot (`lens`) | Tiêu cự, độ sâu trường ảnh, lấy nét | SCH | có trong schema và có dữ liệu | `$defs.shot_cine.lens.feel/dof/focus` | `everything sharp from the elder tree to the tree line` (elder-thirty/visual/cine-01.json) |
| Chuyển cảnh (`transition_in`) | Kiểu chuyển vào shot và lý do | SCH | có trong schema và có dữ liệu | `shot_cine.transition_in.type/why` | `the chapter opens from black onto the clearing` (elder-thirty/visual/cine-01.json) |
| Âm thanh (`sound`) | Tiếng động, nhạc, im lặng | SCH | có trong schema và có dữ liệu | `shot_cine.sound.sfx/music/silence` | `the spring talking to itself` (elder-thirty/visual/cine-01.json) |
| Diễn xuất (`performance`) | Cảm xúc từ đâu đến đâu, mặt, thân, hướng nhìn, giọng | SCH | có trong schema và có dữ liệu | `$defs.performance` | `drifts to the road, then locks on the woman and child climbing the slope` (elder-thirty/visual/cine-01.json) |
| Biểu cảm trên khung (`expressions`) | Nét mặt từng người trong một khung | SCH | có trong schema và có dữ liệu | `$defs.keyframe_cine.expressions` | `Brow a little drawn, eyes steady on the woman and child` (elder-thirty/visual/cine-01.json) |
| Tờ tham chiếu hình (`reference`) | Dáng, màu, chất liệu, chi tiết cố định, điều không bao giờ có, cho nhân vật, vật, chỗ | SCH S9 | có trong schema, chưa có dữ liệu | `$defs.reference`; chưa được nối vào `look`, `items`, `spots` | — |
| Bảng phân cảnh (`storyboard`) | Các khung theo thứ tự cho một chương | SCH S11 | có trong schema, chưa có dữ liệu | `$defs.storyboard` (code dựng từ shots + keyframes + script) | — |

## 14. Cơ chế memory, thẻ cảnh và bộ kiểm

| Thành phần | Nghĩa | Bàn ở đâu | Trạng thái | Ở đâu | Ví dụ thật |
|---|---|---|---|---|---|
| Tách 'cách viết' khỏi 'viết cái gì' | Giọng train vào model, nội dung nằm ở memory | [62] [98] [193] | có trong code, chưa có trong schema | nguyên tắc của cả `author-memory/` | — |
| Bảng trạng thái tính ra, không viết tay | Mọi ma trận tính từ trạng thái đầu + thay đổi | [92] [174] [193]; KBS | có trong code, chưa có trong schema | `authormem/state.py`; lệnh `state` | — |
| Chia memory thành phần nhỏ, mỗi phần một file | world/, characters/, journey/ | [526] | có trong code, chưa có trong schema | cấu trúc thư mục; lệnh `parts` | — |
| Định dạng lưu: JSON theo tầng + Python thuần | Không cài thêm thư viện | [174] [193] | có trong code, chưa có trong schema | toàn bộ `worlds/*/`, `authormem/` | — |
| Lưu bằng bảng tính, SQLite hay CSDL đồ thị | Các lựa chọn lưu khác | [174] | bỏ | chọn JSON; SQLite để khi memory lớn | — |
| Trạng thái duyệt từng mục (`status: reviewed`) | Thẻ chỉ lấy mục đã duyệt | [180] [193]; KBS | có trong schema, chưa có dữ liệu | các trường `status` trong schema; hai thế giới chưa duyệt | — |
| Hàm cắt thẻ cảnh (đạo diễn chọn memory) | Chỉ đưa writer phần memory liên quan | [86] [174] [180] | có trong code, chưa có trong schema | `card.py`; lệnh `card` | — |
| Thẻ có cảnh trước, cảnh sau, tóm tắt xa và gần, đoạn ngay trước | Ghép prompt như DOC và Re3 | [201]; KBS | có trong code, chưa có trong schema | `card.py`; `drafts/<mã cảnh>.txt` | — |
| Ba cách trình bày thẻ (`lines`, `brief`, `json`) | Thử nhiều khuôn thẻ trước khi chốt | [180] [193] [400] | có trong code, chưa có trong schema | `card --format` | — |
| Thẻ train cùng khuôn với thẻ viết | Chỉ ghi điều đọc được từ đoạn văn | [98] [193]; README | có trong code, chưa có trong schema | `train_card.py`; `card --format train` | — |
| Ngân sách độ dài thẻ (`--budget`) | Bỏ bớt mục ít quan trọng, giữ lõi | [752]; DX #6; [686] | có trong code, chưa có trong schema | `card --budget N` | — |
| Lọc thẻ theo điểm nhìn | Ý nghĩ người khác chỉ lộ qua lời và hành động | DX #6 | có trong code, chưa có trong schema | `card.py` | — |
| Gợi tả cảnh qua tâm trạng điểm nhìn | Chi tiết bối cảnh hợp tâm trạng | [752]; DX #13 | có trong code, chưa có trong schema | `card.py` | — |
| Mục 'Người đọc biết gì' trên thẻ | Điều chưa được nói thẳng, khoảng cách người đọc với nhân vật | DX #2 | có trong code, chưa có trong schema | `card.py` | — |
| Dòng 'Lần trước của tuyến này' | Nối mạch khi hai tuyến đan nhau | [686] | có trong code, chưa có trong schema | `card.py` | — |
| In tiền sử và xã hội liên quan lên thẻ | Tiền sử in khi liên quan người có mặt hay bí mật; ghi rõ người viết biết, nhân vật không | [573] [581] | có trong code, chưa có trong schema | `card.py` | — |
| Sáu khối nền làm danh sách soát | Nhân vật, thoại, điểm nhìn, lối kể, bối cảnh, cốt truyện | [111] [180] [193] | có trong code, chưa có trong schema | cảnh báo `BLOCKS` | — |
| Thẻ nhân vật không quá một màn hình | Giới hạn độ dài thẻ nhân vật | [180] [193] | có trong code, chưa có trong schema | cảnh báo `SHEET_LONG` | — |
| Kiểm: tên không trùng tên cấm (so từ trọn) | Chặn tên có thật, tên gốc | [73] [98] [193]; CH #18 | có trong code, chưa có trong schema | lỗi `NAME_BANNED` | — |
| Kiểm: thay đổi chỉ qua sự kiện, không nhảy cóc | Quan hệ, hiểu biết, sức mạnh, vật chỉ đổi khi có sự kiện | [86] [92] [193] | có trong code, chưa có trong schema | `state.py`; lỗi `KNOW_DOWN`, `DEBT`, `GRUDGE` | — |
| Kiểm: không dùng sức mạnh, vật chưa có | Không dùng chiêu chưa học, vật không giữ | [86] [193] | có trong code, chưa có trong schema | lỗi `SKILL`, `ITEM`, `WEAPON`, `NEEDS_ITEM`, `MANUAL` | — |
| Kiểm: không hành động theo bí mật chưa biết | Nhân vật chỉ hành động theo điều đã biết hoặc nghi | [92] [98] [193] | có trong code, chưa có trong schema | lỗi `SECRET`, `SECRET_EARLY` | — |
| Kiểm: ký ức gợi lại phải có thật | Không gợi ký ức chưa có | [92] [193] | có trong code, chưa có trong schema | lỗi `RECALL` | — |
| Kiểm: ngày, tuổi, thời gian đi khớp bản đồ | Không đi nhanh hơn đường cho phép | [193] [519] | có trong code, chưa có trong schema | lỗi `TRAVEL` | — |
| Kiểm: người chết không có mặt, tối đa 5 người, điểm nhìn có mặt | Ràng buộc người trong cảnh | [519]; KBS | có trong code, chưa có trong schema | lỗi `DEAD`, `PRESENT_MAX`, `POV` | — |
| Kiểm mềm: thử thách không nhẹ dần, gieo lâu chưa trả | Chỉ cảnh báo | [180] [193] | có trong code, chưa có trong schema | cảnh báo `STAKES`, `PLANT_OPEN` | — |
| Kiểm cuối truyện | Câu hỏi chưa trả lời, còn tin sai, người đọc chưa biết, cung chưa tới đích | [1122] | có trong code, chưa có trong schema | cảnh báo `QUESTION_OPEN`, `FALSE_LEFT`, `READER_BEHIND`, `ARC_END` | — |
| Kiểm lời thề, ấn tín, tà thuật, ngày lễ, giới hạn dùng | Các phép kiểm của lõi và gói trung cổ | CH #3, #9, #12, #16, #17 | có trong code, chưa có trong schema | `OATH`, `OATH_AGAINST`, `BOUND`, `WITCHCRAFT_SEEN`, `FEAST_FIGHT`, `USE_LIMIT`, `COST_UNPAID`, `METER`, `RELEASE` | — |
| Kiểm: người phe có mặt khi phe thua mà không ra tay | Phải ghi `holds_back` | SCH (2026-12-16) | có trong code, chưa có trong schema | cảnh báo `THREAT_IDLE` | — |
| Kiểm bài viết: tên riêng phải có trong thẻ | Tên của thế giới mà không có trong thẻ là lỗi | [73] [98] [193] | có trong code, chưa có trong schema | `draft.py`: `NAME_OUTSIDE`, `NAME_UNKNOWN` | — |
| Kiểm bài viết: lặp chuỗi, lời kể dùng 'tôi' | Cảnh báo lặp 8 tiếng và ngôi thứ nhất ngoài thoại | [400]; [201] | có trong code, chưa có trong schema | `draft.py`: `REPEAT`, `PERSON` | — |
| Kiểm bài viết: không thêm chi tiết ngoài thẻ | Bài không được bịa sự việc ngoài thẻ | [62] [98] [193] | chỉ bàn, chưa làm | README: kiểm bài viết không biết bài có thêm chi tiết ngoài thẻ | — |
| Rút sự thật từ bài viết để dò mâu thuẫn rồi tự sửa | Kiểm sau khi viết kiểu Re3 | [201]; KBS | bỏ | Re3: không cải thiện gì (0,26 so với 0,29); ghi là 'chưa thử, không dựa vào' | — |
| Sinh memory theo từng lượt cho mỗi tầng | Mỗi tầng một lượt, ghi vào một kho chung (Agents' Room) | [180] [193] [201] | có trong schema, chưa có dữ liệu | khung đề xuất theo vai `$defs.proposal`/`op`/`review` (SCH S7); chưa có bản ghi trong hai thế giới | — |
| Sinh thế giới đầy đủ theo khuôn rút từ tác giả | Bước 5 của thứ tự dựng | [174] [193] [400] | chỉ bàn, chưa làm | README: chưa có bước sinh thế giới đầy đủ | — |
| Đường nạp văn: đề xuất mục memory từ chương truyện thô | Đọc một chương, đề xuất nhân vật, lời thề, ai biết gì ở dạng nháp | [1938] [1972] (việc B) | chỉ bàn, chưa làm | chưa có cho memory (chỉ có rút thẻ train) | — |
| Tách lõi chung và gói thể loại | Lõi dùng chung, gói kiếm hiệp, gói trung cổ và gói cổ tích hai xứ (`packs/faery.py`) | [1710] [1725] [1752]; KK; CH mục 3 | có trong code, chưa có trong schema | `authormem/genre.py`, `packs/wuxia.py`, `packs/medieval.py` | — |

## 15. Đã bàn nhưng chưa làm

Mỗi dòng: thành phần, rồi việc cần làm nếu muốn đưa vào memory.

### Chỉ bàn, chưa làm (51)

- **Vùng nào giáp vùng nào** (Thế giới, địa lý và đặt tên): Thêm `regions[].borders` (mã vùng) và phép kiểm route chỉ nối vùng kề nhau.
- **Học khuôn tên từ tác giả (cách 4)** (Thế giới, địa lý và đặt tên): Có kho văn; tách tên riêng, đếm số âm tiết và chữ chỉ loại, ghi vào hồ sơ tác giả mục `naming`.
- **Frontier model sinh tên theo khuôn (cách 2)** (Thế giới, địa lý và đặt tên): Viết bước đề xuất tên (gọi model lớn, có phép), đưa qua bộ kiểm tên cấm, để ở trạng thái nháp.
- **Công cụ sinh thế giới mới từ khuôn (việc C)** (Thế giới, địa lý và đặt tên): Bước gọi model lớn sinh nhiều bộ tên + bộ kiểm tên cấm/trùng + trạng thái nháp chờ duyệt.
- **Tên cấm của chính tác giả** (Thế giới, địa lý và đặt tên): Rút toàn bộ tên riêng từ kho văn rồi cộng vào `banned_names`.
- **Địa danh hoàn toàn hư cấu hay pha thật** (Thế giới, địa lý và đặt tên): Đếm địa danh thật trong kho văn rồi quyết giữ hay thay.
- **Tên Tây trong văn tiếng Việt** (Thế giới, địa lý và đặt tên): Nếu cần: thêm `naming.transliteration` và kiểm tên theo quy ước đó.
- **Tên tháng** (Thế giới, địa lý và đặt tên): Thêm `calendar.months` và in tên tháng lên thẻ.
- **Nơi chốn quen thuộc phản ánh nhân vật** (Thế giới, địa lý và đặt tên): Thêm `characters[].home_spots` (mã chỗ) và in khi nhân vật ở đó.
- **Nối người đứng đầu với thẻ nhân vật** (Phe phái và xã hội): Thêm `factions[].leader` (mã nhân vật) và kiểm mã tồn tại.
- **Thành viên và thứ bậc nội bộ** (Phe phái và xã hội): Thêm `factions[].ranks` và `character.rank`, kiểm lệnh trên dưới.
- **Chức vị, người kế vị, minh chủ võ lâm** (Phe phái và xã hội): Thêm `factions[].succession` và thay đổi `office`, sau khi kiểm trên tác phẩm.
- **Quy ước giang hồ (danh dự môn phái, thù giữa phái, tranh ngôi)** (Phe phái và xã hội): Đọc kho văn, chốt mục nào cần, rồi thêm vào gói kiếm hiệp.
- **Người ở thời khác nói và nghĩ khác** (Phe phái và xã hội): Thêm `society.speech` (từ, đề tài hợp thời) và in khi cảnh có thoại.
- **Chiến tranh, vây thành, chuộc tù binh** (Phe phái và xã hội): Thêm loại thay đổi `siege`/`ransom` và trạng thái tù binh trong gói trung cổ.
- **Toà án Giáo hội** (Phe phái và xã hội): Thêm thay đổi `trial` và hậu quả `status` trong gói trung cổ.
- **Cuộc truy tìm (quest), hội đấu thương** (Phe phái và xã hội): Kiểm trên nguồn trung cổ; nếu cần, thêm kiểu chặng `quest` và cảnh `tourney`.
- **Bộ quy tắc hiệp sĩ (thay hiệp nghĩa)** (Phe phái và xã hội): Thêm `society.code` và phép kiểm hành động trái quy tắc.
- **Tên chiêu thức** (Hệ thống sức mạnh và phép): Thêm `skills[].moves[]` và mức tác giả đọc tên chiêu (`often/rare/never`) trong hồ sơ.
- **Luật 'mỗi tầng ít nhất một tháng' thành phép kiểm** (Hệ thống sức mạnh và phép): Thêm `skills[].min_days_per_level` và lỗi khi `power` lên tầng sớm hơn.
- **Nguồn gốc phép (tự nhiên, hắc thuật, ơn trên, tiên)** (Hệ thống sức mạnh và phép): Thêm `magic.origin` (enum) trong gói trung cổ.
- **Kiểu hệ thống sức mạnh rút từ tác giả** (Hệ thống sức mạnh và phép): Đọc kho văn, ghi kiểu hệ thống vào hồ sơ tác giả, đối chiếu với gói thể loại.
- **Bí ẩn: điều người đọc chưa khẳng định cũng chưa phủ định** (Bí mật, hiểu biết và tiền sử): Thêm cờ `mystery` cho câu hỏi và mục 'người đọc đang đoán' trên thẻ.
- **Dự định lộ bí mật ở chặng nào** (Bí mật, hiểu biết và tiền sử): Thêm `secrets[].reveal_plan` (mã cảnh) và cảnh báo lộ sớm hay trễ.
- **Quá khứ riêng** (Nhân vật): Thêm `character.backstory[]` (mã prehistory) và in khi nhân vật có mặt.
- **Thang điểm tình cảm (−3 đến +3)** (Quan hệ và tình cảm (ma trận quan hệ)): Thêm `feeling_score` vào quan hệ và cảnh báo khi điểm nhảy cóc không có sự kiện.
- **Sườn hành trình rút từ tác giả** (Hành trình và tuyến truyện): Gắn nhãn chặng trên kho văn, ghi khuôn vào hồ sơ tác giả, kiểm hành trình mới theo khuôn.
- **Vài ý nghĩ chính của nhân vật điểm nhìn** (Cảnh): Thêm `scenes[].pov_thoughts[]` (1–3 câu) và in lên thẻ.
- **Chủ đề rút từ lựa chọn và kết cục quen thuộc của tác giả** (Chủ đề): Gắn nhãn lựa chọn và kết cục trên kho văn rồi ghi vào hồ sơ tác giả.
- **Chủ đề phụ** (Chủ đề): Cho phép nhiều `themes` có `rank` và để cảnh trỏ tới chủ đề phụ.
- **Hình ảnh lặp lại (motif)** (Chủ đề): Thêm `themes[].motifs[]` và đếm lần xuất hiện qua các cảnh.
- **Hồ sơ tác giả (`authors/<mã>/profile.json`)** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Tạo `authors/`, định dạng `profile.json`, lệnh `parts` đếm mục hồ sơ; chờ kho văn để điền.
- **Khuôn tên theo loại tên** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Mục `naming` của hồ sơ + cảnh báo trong `check` khi tên lệch khuôn.
- **Ngôi kể và khoảng cách** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Gắn nhãn tay trên mẫu cảnh rồi ghi mục `nar.*` của hồ sơ.
- **Nhịp câu** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Ghi trung vị và khoảng từ kho văn vào hồ sơ; `draft-check` cảnh báo ngoài khoảng.
- **Tỉ lệ lời thoại và thói quen lời thoại** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Ghi khoảng tỉ lệ thoại và động từ dẫn vào hồ sơ; kiểm trong `draft-check`.
- **Từ chức năng (Delta)** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Ghi vectơ từ chức năng của tác giả và kiểm bài viết theo chương.
- **Khuôn dựng cảnh chi tiết** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Gắn nhãn 20–30 cảnh mỗi cuốn, điền `scene_patterns`, in 'Khuôn cảnh của tác giả' lên thẻ.
- **Quy ước thể loại theo cách tác giả dùng (`often/rare/never`)** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Mục hồ sơ trỏ mã tính năng của gói kèm mức; thẻ dùng mức để bỏ chi tiết.
- **Dấu hiệu giọng (tần suất, trần, ngữ cảnh)** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Đếm dấu hiệu trên 10.000 chữ, đặt trần, cảnh báo khi writer lạm dụng.
- **Lớp genre / author / work / unsure / translation** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Trường `layer` + `contrast` + kho đối chiếu R; chỉ `author` có trích từ ≥2 cuốn.
- **Sổ tác phẩm (`corpus/works.json`)** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Tạo `corpus/works.json` khi có kho văn.
- **Lớp thể loại (`genres/<thể loại>/baseline.json`)** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Đo trên kho đối chiếu R rồi ghi baseline.
- **Thẻ in hai khối 'Giọng tác giả' và 'Quy ước thể loại'** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Thêm `meta.author` và hai khối in trong `card.py`.
- **Tham chiếu mục hồ sơ (`style_refs`)** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Trường `style_refs` ở cảnh và `rules.json`; thẻ in kèm mã mục.
- **Ổn định qua người dịch (`stable_across_translators`)** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): So hai bản dịch của cùng tác giả, gắn nhãn cho từng mục đo đếm.
- **Gói ngôn ngữ** (Lối kể, khuôn dựng cảnh, hồ sơ tác giả): Tách luật ngôn ngữ của `draft.py` thành `packs/lang_*.py` chọn theo `meta.lang`.
- **Kiểm bài viết: không thêm chi tiết ngoài thẻ** (Cơ chế memory, thẻ cảnh và bộ kiểm): Giám khảo so từng câu với thẻ (có `scripts/judge.py` cho 'bám thẻ' ở pipeline) rồi đưa vào `draft-check`.
- **Sinh thế giới đầy đủ theo khuôn rút từ tác giả** (Cơ chế memory, thẻ cảnh và bộ kiểm): Cần hồ sơ tác giả; chạy vai story_architect ghi `proposal` rồi người duyệt.
- **Đường nạp văn: đề xuất mục memory từ chương truyện thô** (Cơ chế memory, thẻ cảnh và bộ kiểm): Bước gọi model lớn đọc chương, ghi `proposal` nháp vào memory, người duyệt từng mục.

### Đã bỏ (7)

- **Tự đặt tên bằng tay (cách 1)** (bỏ vì: không chọn: chậm, khó đủ số lượng): Không cần làm; vẫn sửa tay được trong JSON.
- **Ghép tên bằng code (cách 3)** (bỏ vì: không chọn: ra tên vô nghĩa, phải lọc; đã chọn cách 4 + 2): Viết bảng chữ và hậu tố cùng bộ lọc nghĩa nếu muốn dùng lại.
- **Thứ bậc cao thủ thành danh sách có kiểm / bảng xếp hạng** (bỏ vì: không có nguồn học thuật; `packs/wuxia.py` NOT_DEFINED): Thêm `power.ranks` có thứ tự và cảnh báo khi người thấp thắng người cao không có lý do.
- **Nhánh giả định** (bỏ vì: bằng chứng yếu: bỏ đi chỉ giảm 1,50 điểm): Thêm `branches[]` mỗi mục là điều kiện + diễn biến, không vào trạng thái.
- **Nối giá trị xoay với chủ đề** (bỏ vì: trang của McKee không nói vậy; ý lấy từ bản tóm tắt nên bỏ): Thêm `value.theme` nếu tìm được nguồn gốc ủng hộ.
- **Lưu bằng bảng tính, SQLite hay CSDL đồ thị** (bỏ vì: chọn JSON; SQLite để khi memory lớn): Viết lớp đọc/ghi SQLite giữ nguyên cấu trúc khi cần.
- **Rút sự thật từ bài viết để dò mâu thuẫn rồi tự sửa** (bỏ vì: Re3: không cải thiện gì (0,26 so với 0,29); ghi là 'chưa thử, không dựa vào'): Thử kiểm dựa trên trạng thái theo chặng nếu cần.

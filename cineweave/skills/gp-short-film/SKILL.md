---
name: gp-short-film
description: Make or change a code-drawn 2D short film (Blender Grease Pencil, vertical 9:16) in cineweave/learn - from a script to a storyboard, a draft, a self-review and the full-quality mp4 - using the persisted cast (character Sao, outfits, emotions), reusable sets and props, and the shared pipeline in studio/film.py. Use when the user asks for a new short film, clip or scene with the existing character, a new outfit / emotion / prop / background ("asset"), a fix to drawing, shading or motion in a film, or says "phim ngắn", "dựng phim", "vẽ hoạt hình", "animation", "nhân vật Sao", "bối cảnh", "đạo cụ", "bảng phân cảnh", "render bản nét".
---

> **Where the code lives now (2026-12-27, layered package).** Library code is in `src/cineweave/animation/`
> (`core`: gpkit, char · `character`: cast, acting, checks · `motion` · `stage`: sets, props · `audio`: music ·
> `film`: film, assets). Each film is one file in `films/` at the repository root; one-off tools are in
> `tools/animation/`. Memory code is `src/cineweave/learning/` (`python -m cineweave.learning.mem3 ...`).
> Rendered frames still go to `cineweave/learn/studio/out/`. Run from anywhere:
> `python -m cineweave.animation.film.film <name> check|board|render|post`, or `python films/<name>.py check`.
> The older commands below (`python film.py ...` in `studio/`, `python -m mem3 ...` in `cineweave/learn`) still work
> through forwarding stubs. Where the text says `studio/<x>.py`, read the new location. Map: `cineweave/docs/architecture.md`.


# Code-drawn 2D short film (cineweave/learn)

Everything is drawn by Python code in Blender Grease Pencil and rendered headless. The character, her outfits, the
set and the props are **assets with a record in memory**; a film file only says who is where, doing what, in which
frame. Never redraw an asset inside a film file: load it by name, or add a new asset first.

Run from `cineweave/learn/studio` with the repo venv: `../../../.venv/bin/python <file> ...`.

## The assets

| Kind | Record (`cineweave/learn/memory/cast/`) | Code | Use |
|---|---|---|---|
| Character | `characters/sao.json` (bone lengths, face, hair, palette, drawing rules) | `cast.py` | `cast.load("sao", "winter")` |
| Outfit | `outfits/<id>.json` | `cast.py` | second argument of `cast.load` |
| Emotion | `emotions.json` (named presets) | `acting.py` | `acting.face(ch, "happy")`, `acting.face_track(...)` |
| Set | `sets/winter_night.json` (layers, parallax, light, rules) | `sets.py` | `sets.load("winter_night", lamp=(x, y))` or `lamp=None` |
| Prop | `props/snowman.json`, `props/street_lamp.json` | `props.py` | `props.draw_snowman(pen, props.snowman_state(mood=1), f)` |
| Walk / run | (parameters in `motion.py`) | `motion.py` | `motion.travel(n, lambda f: (run, walk))`, feet stay planted |

`python assets.py list` prints every asset; `python assets.py sheet` renders the sets and props; `python cast.py
sheet sao` renders the character sheets. Read the record's `rules` before drawing with an asset: they hold the
corrections the user already asked for (proportions, arm layering, shading).

## The flow

0. **Idea.** With no script yet, pick or write an entry in `cineweave/learn/memory/ideas.json` and follow the playbook
   `shortform-episode-hook-beats-reward` (premise table → beat sheet with seconds → frame-1 hook → reward). A dance uses
   `dance-loop-groove-layers`; a look upgrade of the character uses `chibi-look-upgrade-pass`. To learn more first:
   `python tools/crawl.py pack <topic> "tag:..."` builds a read pack from open Q&A; a reader agent turns it into a note
   (`briefs/reader.md`), then `python -m mem3 build && python -m mem3 train`.
1. **Recall.** From `cineweave/learn`: `python -m mem3 query "<what the film needs>"` and read the playbooks it
   returns (`memory/tier3/*.md`); `short-film-flow-script-to-final` is the one for this flow.
2. **Script.** A short table like `studio/short_script.md`: shot, frames (24 per second), camera, action, emotion.
   30 to 60 seconds is 720 to 1440 frames; one idea per shot.
3. **Film file.** `python film.py new <name>` copies `film_template.py`. Fill in `SHOTS`, `tracks()` (poses per
   frame), `camera()`, `build()` (put set, props and actors on `film.Stage`), `TEXTS`, `BOARD`. `studio/short.py`
   is the full example (9 shots, two characters, a hand-held prop, an outfit change).
4. **Check without rendering.** `python film.py <name> check` (shots contiguous, texts and board inside the film,
   the film's own `check()`), and `python -m unittest discover -s tests` from `cineweave/learn`.
5. **Storyboard.** `python film.py <name> board` → `out/<name>_board.jpg`. Look at it at full size. Send it to
   the user when the staging is new.
6. **Draft.** `python film.py <name> render --draft` (540x960, about 1 minute per second of film), then
   `python film.py <name> sheet --draft`. Close frames for acting: `python film.py <name> review a b step`.
7. **Self-review, then the user's verdict.** Open every sheet and several frames at full size. Look for: body
   proportions and arm layering, a face that goes grey or half dark, cast shadows that point the wrong way or float,
   feet sliding, text touching a prop. Fix and re-render before sending. The user approves each version herself;
   do not start the full render before she has approved the draft.
8. **Final.** `python film.py <name> render` (1080x1920, about 4 frames a minute with two jobs: a 36 s film takes
   3.5 to 4 hours; run it in the background, a re-run renders only the missing chunks), then `sheet`, check the
   printed size, frame count and duration, review the frames taken from the mp4 itself, copy the mp4 to
   `cineweave/learn/samples/`, commit and send.
9. **Learn.** Log the result: `PYTHONPATH=. python -c "from mem3 import consolidate as c; c.practice(task, ids,
   outcome, note, sample)"` with the `pb:` and `as:` ids used, then `python -m mem3 build` and
   `python -m mem3 train --epochs 300`. A correction from the user goes into the asset record's `rules` and, when
   it is a method, into a playbook.

Changing only the on-screen text needs no render: edit `TEXTS` and run `encode` (text is composited at encode time).
10. **Post text.** After the user approves the final film, fill `POST = dict(title, hook, description, tags)` in the
   film file and run `python film.py <name> post` → `out/<name>_post.md` (it refuses a title over 60 characters, a
   hook over 80, a description whose first line repeats the hook, and fewer than 3 or more than 8 tags). Write it in
   the language of the text on the film. Title: the film's name plus what happens, no clickbait. Hook: one line that
   points at a moment the viewer can wait for (the drum fill, the outfit change). Description: what happens, one
   line inviting a reaction, then how it was made and where the music comes from. Claim only what is true of the
   film (duration, loop, public-domain melody). Send the text in the chat together with the film.

## Adding an asset

- **Outfit or emotion:** add the JSON record (copy a sibling), then `python cast.py sheet sao` and look at it.
- **Prop:** a record in `memory/cast/props/` (proportions, palette, states, rules) and a `draw_<prop>(pen, state, f)`
  function in `props.py` that draws around the origin with the pen's light. Put it on stage with
  `st.prop(x, y, lambda pen: props.draw_<prop>(pen, state, f))`: contact shadow and cast shadow come from the stage.
- **Set:** a record in `memory/cast/sets/` and a class in `sets.py` with `build_background()` (layers with a
  parallax factor), `light(x, y)` and `shadow_on_snow(...)` or its equivalent for that ground.
- Add the new id to `PANELS` in `assets.py` when it should appear on the asset sheet, run the tests, rebuild memory.

## Rules that came from the user's reviews

- One uniform comic style; check every drawing at full size before showing it.
- Same character in every shot: only outfit and emotion change. Bones never stretch (`cast.py check sao`).
- Arms: shoulder to fingertip is shorter than hip to neck; in three-quarter view the far arm is drawn behind the body.
- Light has a place: inside the lamp's pool the shade and the ground shadow come from the lamp only, outside it from
  the moon only; skin in shade stays skin-coloured; contact shadows are thin bands.
- Films are vertical 9:16.
- A refactor of shared drawing code must leave approved films unchanged: re-render a few frames and compare them
  with the stored frames pixel for pixel.

## Nhạc và đổi trang phục (từ phim `gift.py`)

- Nhạc: viết giai điệu phạm vi công cộng trong `studio/music.py` (tổng hợp bằng numpy, không tải file). Chọn nhịp sao
  cho 1 phách là số khung nguyên (144 phách/phút = 10 khung ở 24 khung/giây) rồi đặt động tác theo phách. File phim
  khai `audio(path)`; `encode` tự ghép và phim phải dài đúng bằng bản nhạc.
- Trang phục mới: thêm hồ sơ `memory/cast/outfits/<tên>.json`, ghi tên vào `outfits` của nhân vật, chỉ thêm kiểu vẽ
  mới trong `cast.py` khi chưa có; không đổi bộ xương. Xem `python cast.py sheet` ở cỡ thật trước khi dùng.
- Đổi đồ trên màn hình: hai đoạn diễn xuất, mỗi đoạn một `cast.load`; đổi ở một khung rơi đúng phách, dưới một chớp
  sáng che kín cả mũ lẫn giày (soát khung đổi ở cỡ thật), nhân vật không đổi chỗ đứng.
- Sau khi sửa `cast.py`, render lại một khung của phim cũ và so với khung đã duyệt: phải sai khác 0.

## Kiểm tra tay trên bộ xương (bắt buộc trước khi gửi bản nháp)

Đo độ dài xương là chưa đủ: dáng có xương đúng vẫn vẽ ra tay sai. `cast.pose_issues(ch, pose, prev)` bắt các lỗi người
xem thấy, và `check()` của file phim phải chạy nó trên **mọi khung** (xem `gift.check`):

- nhìn thẳng mà hai tay ở hai lớp khác nhau (một tay sau thân, một tay trước đầu): đặt `far_mid=1, near_mid=1`;
- khuỷu vắt sang bên kia thân (tay bắt chéo qua ngực) và khuỷu lật chiều gập giữa hai khung: khi cần đưa bàn tay tới
  một điểm, dùng cách giải giữ khuỷu ở phía ngoài (`gift.reach_bent`), không để bộ giải tự chọn nghiệm;
- bàn tay vẽ đè lên mặt, bàn tay khuất sau thân;
- tay giật quá 45 độ trong một khung: làm mượt góc tay trong từng đoạn giữa hai lần cắt cảnh.

Phép kiểm tra này chỉ thấy bộ xương. Sau khi nó đạt vẫn phải soi khung hình ở cỡ thật quanh mọi đoạn đổi động tác.

## Vòng nhảy lặp theo nhạc đổi nhịp (từ phim `dance.py`)

- Viết **một bản đồ nhịp** `SEGS = [(số phách, số khung mỗi phách)]` và cho cả nhạc (`music.jingle_build`) lẫn điệu
  nhảy đọc nó (`music.tempo_map`). Tính thời gian theo phách (`beat_frame`, `unit_at`), không theo số khung, để đổi
  nhịp hay đổi số hình/giây không phải viết lại động tác.
- Cấu trúc người dùng đã duyệt: chậm, một đoạn trống chuyển, cao trào nhanh hơn và dài, đi xuống, kết, rồi mới lặp.
  Nhịp đoạn kết phải bằng nhịp đoạn mở để mối nối không giật. Không phát lại cùng một câu nhạc hai lần liền nhau và
  không mở cao trào bằng nửa sau của đoạn chậm; muốn dài thì lặp điệp khúc ở giọng cao hơn một cung.
- Mỗi phách một dáng khoá; làm mượt **vòng tròn** (dáng cuối nối dáng đầu). Phần mềm bám theo (chuông mũ, tóc, gấu váy)
  mô phỏng qua ba vòng rồi lấy vòng cuối. Tuyết, lấp lánh và đuôi vang của nhạc cũng phải tuần hoàn theo độ dài phim.
- Giữ góc mỗi tay trong một khoảng cố định và nội suy thẳng; nội suy theo đường ngắn nhất làm tay quay vòng qua thân.
  Đổi dáng lớn thì cho thời gian chuyển dài hơn.
- Cú đá: chân trụ thẳng, chân đá thẳng sang bên; gối trụ gập và chân nhấc thấp bị người dùng chê là dáng kì.
- `check()` phải soát thêm bước nhảy ở mối nối vòng lặp (không lớn hơn bước lớn nhất trong phim).
- Gửi nhạc cho người dùng nghe và chọn trước khi dựng dài; mỗi lần đổi độ dài nhạc là một lần render lại bản nháp.
- 60 hình/giây ở 1080x1920 mất khoảng 9 giờ trên máy 4 nhân. Tác vụ nền bị dừng sau 2 giờ và tiến trình tách rời
  chết khi phiên nghỉ, nên chạy `render` thành từng lượt nền 2 giờ (nó tự làm tiếp từ khung còn thiếu). Máy CPU của
  Kaggle chậm gấp đôi; `learn/samples/jingle_loop_render.ipynb` là bản chạy trên Colab, lưu khung vào Drive.

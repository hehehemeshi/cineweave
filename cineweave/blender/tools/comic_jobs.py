"""Ghép danh sách bản vẽ cần model vẽ thành design/colab/run.py (CFG + ROUNDS + INPUTS + design/colab/cell.py).

    python tools/comic_jobs.py s1-2-poses [--kaggle file.py]

Mỗi đợt vẽ là một mục trong RUNS: các vòng (round) chạy lần lượt; bản vẽ của vòng trước dùng làm ảnh mẫu cho vòng sau
(tấm chuẩn của nhân vật mới -> các dáng của nhân vật đó). Ảnh mẫu lấy từ samples/thiet-ke; tên ảnh không có trong SRC thì
phải là bản vẽ của một vòng trước trong cùng đợt.
--kaggle: ghi thêm bản chạy trên Kaggle (kết quả lưu vào /kaggle/working/out và in vào nhật ký của lần chạy; đẩy lên và
tải về bằng tools/kaggle_art.py).
"""
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parents[1]
SRC_DIR = HERE / "samples" / "thiet-ke"
CFG = {"gguf": "Qwen-Image-Edit-2509-Q3_K_M.gguf", "steps": 8}
AREA = 640 * 960                                   # cỡ lớn nhất của ảnh mẫu gửi đi (số điểm ảnh)

# ảnh mẫu: tên -> file trong samples/thiet-ke
SRC = {
    "gerwin": "comic-v2/gerwin.png", "ermyn": "comic-v4/ermyn.png", "wife": "comic-v2/wife.png",
    "ermyn_bed": "comic-v6/ermyn_bed.png", "fell_lie": "comic-v5/fell_lie.jpg", "fell_stand": "comic-v5/fell_stand.jpg",
    "bg_yard": "comic-v4/bg_yard.png", "bg_room": "comic-v4/bg_room.png", "bg_door": "comic-v6/bg_door.png",
    # bản vẽ của đợt s1-2-poses, dùng làm mẫu cho đợt s1-2-fix
    "soldier": "comic-v7/soldier.png", "odric_mule": "comic-v7/odric_mule.png", "ragnald_talk": "comic-v7/ragnald_talk.png",
    "ragnald_order": "comic-v7/ragnald_order.png", "gerwin_guard": "comic-v7/gerwin_guard.png",
    "gerwin_defy": "comic-v7/gerwin_defy.png", "ermyn_bed_plead": "comic-v7/ermyn_bed_plead.png",
    # cảnh s2-1: Gerwin sau đêm bị đánh (tấm mẫu gốc đã bỏ chuôi gươm, tóc dính máu khô; làm bằng mã, không đưa vào phim)
    "gerwin_hurt": "comic-v8/gerwin_hurt.png", "fell_sit": "comic-v3/fell.png",
    "child": "comic-v6/child.png", "ermyn_stool": "comic-v10/ermyn_stool.jpg", "ermyn_walk": "comic-v10/ermyn_walk.jpg",
    "ermyn_touch": "comic-v10/ermyn_touch.jpg", "odric_offer": "comic-v10/odric_offer.jpg",
    # cảnh s2-3: Gerwin với rìu, Ermyn đứng, Wulfric trong giường, cầu thang
    "gerwin_gone": "comic-v9/gerwin_gone.jpg", "gerwin_axe_walk": "comic-v9/gerwin_axe_walk.jpg", "gerwin_kneel": "comic-v9/gerwin_kneel.jpg",
    "ermyn_tell": "comic-v10/ermyn_tell.jpg", "wulfric_bed": "comic-v10/wulfric_bed.jpg", "bg_stair": "comic-v10/bg_stair.jpg",
    "bg_gate": "comic-v10/bg_gate.jpg",
    "bg_bowerdoor": "comic-v10/bg_bowerdoor.jpg", "ragnald_bag": "comic-v10/ragnald_bag.jpg", "ragnald_cup": "comic-v7/ragnald_cup.png",
    "ragnald_hope": "comic-v10/ragnald_hope.jpg", "odric_lamp": "comic-v10/odric_lamp.jpg", "wulfric_sleep": "comic-v10/wulfric_sleep.jpg",
    "fell_leap": "comic-v7/fell_leap.png",
    "odric": "comic-v7/odric.png", "ragnald": "comic-v7/ragnald.png", "rider_ermyn": "comic-v7/rider_ermyn.png",
    # hai cảnh cuối
    "odric_murmur": "comic-v11/odric_murmur.jpg", "ragnald_ride": "comic-v10/ragnald_ride.jpg", "gerwin_talk": "comic-v5/gerwin_talk.jpg",
}

STYLE = ("Using exactly the drawing style of this picture (realistic adventure comic, fine precise ink lines, hatching, "
         "naturalistic proportions, muted colours), draw a completely different character instead of the man: ")
PAPER = " Plain cream paper background, full body visible, no text."
TWO = " He has exactly two arms and two hands."
SAME_G = (" Keep exactly the same person: the same face, the same short yellow hair, the same clothes and colours, and exactly "
          "the same drawing style, ink line work, hatching and colouring." + TWO + PAPER)
SAME_E = (" Keep exactly the same person: the same young smooth face of a twenty-year-old, the same long black braid, the same "
          "green dress, and exactly the same drawing style, ink line work, hatching and colouring. She has exactly two arms and "
          "two hands. Keep the wooden bed, the pillow and the grey blanket exactly as they are. Plain cream paper background, no text.")
SAME_F = (" Keep exactly the same dog: the same shaggy grey and white coat and red collar, and exactly the same drawing style, "
          "ink line work, hatching and colouring. The dog has exactly four legs and one tail. Plain cream paper background, "
          "whole body visible, no text.")
SAME_M = (" Keep exactly the same person: the same face, hair, beard, clothes and colours, and exactly the same drawing style, "
          "ink line work, hatching and colouring." + TWO + PAPER)
NIGHT = (" Keep exactly the same realistic drawing style, ink line work and hatching. No people, no animals, no text.")
# cảnh s2-1 (rạng đông hôm sau): Gerwin mất gươm, đầu bị đánh
NOSWORD = " He has no sword: the brown leather scabbard hanging from his belt is empty."
BLOOD = " A dark red-brown patch of dried blood mats his yellow hair above his left temple; there is no blood on his face."
HURT = NOSWORD + BLOOD


def job(out, images, prompt, w=768, h=1152, seed=7, **kw):
    """Hai ảnh mẫu thì mỗi ảnh phải nhỏ lại (ref_area) và tranh ra không quá 1056x704, kẻo card 16 GB hết bộ nhớ."""
    if isinstance(images, list) and len(images) > 1:
        kw.setdefault("ref_area", 262144)
        k = min(1.0, (1056 * 704 / (w * h)) ** 0.5)
        w, h = round(w * k / 32) * 32, round(h * k / 32) * 32
    return dict(out=out, images=images if isinstance(images, list) else [images], prompt=prompt, w=w, h=h, seed=seed, **kw)


KEEP = (" Change only the mouth and chin. Keep everything else exactly the same: the same head position and angle, the same eyes, "
        "eyebrows, nose, hair{beard}, clothes and framing, and exactly the same drawing style, ink line work and flat colours.")


def mouth(name, kind, head, who, mood="", size=256, beard=False, seed=11):
    """Vẽ lại ô vuông quanh đầu (góc trên-trái head, cạnh size, theo ảnh gốc) với khẩu hình ngược lại của bản vẽ:
    kind = "open" (bản gốc khép miệng) hoặc "shut" (bản gốc đang mở miệng). tools/comic_mouths.py ghép cái miệng đó vào hình."""
    his = "her" if "woman" in who else "his"
    say = {"open": f"Make this {who} speak: {his} mouth is open in the middle of a word, lips parted, showing the dark inside "
                   "of the mouth and a hint of the upper teeth.",
           "shut": f"Make this {who} close {his} mouth: the lips are together in a firm closed line and no teeth are showing."}[kind]
    keep = KEEP.format(beard=", beard and moustache" if beard else "")
    return job(f"{name}__{kind}_a", name, say + (" " + mood if mood else "") + keep, 768, 768, seed, crop=[head[0], head[1], size])


RUNS = {
    # Cảnh s1-2 (nửa đêm, Ragnald tới bắt người giữ giếng): nhân vật mới, phông đêm, các dáng mới
    "s1-2-poses": [
        [
            job("ragnald", "gerwin", STYLE + "Lord Ragnald, a tall lean nobleman of thirty-two with a hard proud face, short black hair, "
                "a close-trimmed black beard and deep-set dark eyes. He wears a long black surcoat with a grey tower emblem on the chest "
                "over a shirt of mail, a long black cloak hanging from his shoulders, black boots, a sword in a black scabbard at his "
                "belt and a gold ring on his thumb. He stands upright facing the viewer with both hands gripping his sword-belt, his "
                "mouth closed, his look cold." + TWO + PAPER),
            job("odric", "gerwin", STYLE + "Odric, an old steward of sixty-four, small and stooping, with thin white hair, a soft white "
                "beard and mild pale-blue eyes, smiling gently like a kind grandfather. He wears a long plain grey wool gown down to "
                "his feet and a leather girdle from which hang a bunch of iron keys and a little black horn box; simple dark shoes. "
                "No armour and no weapon. He stands a little stooped facing the viewer with his hands folded in front of him." + TWO + PAPER),
            job("soldier", "gerwin", STYLE + "a rough man-at-arms of forty with a broad weathered unshaven face, wearing a plain round "
                "iron helmet with a nose-guard, a shirt of mail down to his knees with a sleeveless grey surcoat over it that has a "
                "black tower emblem on the chest, a leather belt with a sheathed sword, dark hose and worn leather boots. No cloak. "
                "He stands in three-quarter view turned to the left, holding up a burning pine torch in one raised hand, its flame "
                "bright orange and yellow, no smoke; his face is grim." + TWO + PAPER),
            job("decoy", "wife", "Change this woman into a different character and keep the picture otherwise the same: she is now a "
                "serving-woman of thirty with a narrow sly face; a dark blue-grey hood covers her hair instead of the white kerchief; "
                "her dress is plain dark blue-grey wool; she looks down uneasily to one side and wrings her hands in front of her. "
                "Keep exactly the same drawing style, ink line work, hatching, colouring and plain cream paper background. Full body, "
                "no text."),
            job("bg_yard_night", "bg_yard", "Show this exact same place at midnight in early spring: the same cottage, well, stone, "
                "birch trees, fir wood and mountain with its tower in exactly the same positions, but it is a cold clear night. The sky "
                "is deep dark blue with small stars, and a bright half moon hangs low over the fir wood on the right. Cold blue "
                "moonlight; the grass and the turf roof are white with frost; a dim red firelight glow shows inside the dark doorway "
                "of the cottage." + NIGHT, 1280, 720),
            job("bg_night_a", "bg_yard", "Draw a closer view of the front of this same grey field-stone cottage at midnight. The cottage "
                "stands at the left side of the picture and is cut off by the left edge: its rough stone wall and the hanging edge of "
                "its grass turf roof, with an open doorway that has no door leaf, framed by a thick pale oak door-post and lintel; "
                "inside the doorway a warm orange firelight glow. The right two thirds of the picture are open flat ground: short "
                "grass white with frost, empty, with the black fir wood far behind and a bright half moon low above the wood in a deep "
                "blue night sky with a few stars. Cold blue moonlight. No well." + NIGHT, 1280, 720),
            job("bg_night_b", "bg_yard", "Draw a closer view of the front of this same grey field-stone cottage at midnight. The cottage "
                "stands at the left side of the picture and is cut off by the left edge: its rough stone wall and the hanging edge of "
                "its grass turf roof, with an open doorway that has no door leaf, framed by a thick pale oak door-post and lintel; "
                "inside the doorway a warm orange firelight glow. The right two thirds of the picture are open flat ground: short "
                "grass white with frost, empty, with the black fir wood far behind and a bright half moon low above the wood in a deep "
                "blue night sky with a few stars. Cold blue moonlight. No well." + NIGHT, 1280, 720, seed=11),
            job("gerwin_sit", "gerwin", "Draw this same man sitting on a low three-legged wooden stool, seen in three-quarter view turned "
                "to the left, his drawn long sword lying across his knees with both hands resting on it, the scabbard at his belt empty, "
                "his shoulders heavy and tired, his face weary and watchful, looking to the left, his mouth closed." + SAME_G),
            job("gerwin_guard", "gerwin", "Draw this same man standing in three-quarter view turned to the right, holding his drawn long "
                "sword low in his right hand with the point toward the ground, the scabbard at his belt empty, his feet apart, his "
                "face stern and cold, looking to the right, his mouth closed." + SAME_G),
            job("gerwin_defy", "gerwin", "Draw this same man standing in three-quarter view turned to the right, his drawn long sword held "
                "low in his right hand, the scabbard at his belt empty, his left hand raised with the open palm forward in a firm "
                "gesture of refusal, his chin lifted, his face hard and defiant, looking to the right, his mouth open as he speaks." + SAME_G),
            job("gerwin_strike", "gerwin", "Draw this same man seen from the side, lunging to the right and slashing with his long sword "
                "held in his right hand, the arm stretched out, the scabbard at his belt empty, his blue cloak flying behind him, his "
                "teeth bared and his face fierce." + SAME_G),
            job("gerwin_down", "gerwin", "Draw this same man lying unconscious on the ground on his stomach, seen from the side, stretched "
                "out with his head at the right, his face turned toward the viewer with his eyes closed and his mouth closed, one arm "
                "stretched out in front of him with the open hand empty, his blue cloak spread over his back, the scabbard at his belt "
                "empty. No blood." + SAME_G, 1152, 768),
            job("ermyn_bed_sleep", "ermyn_bed", "Draw this same young woman in the same wooden box-bed under the same grey blanket, but now "
                "lying back with her head on the pillow, asleep and feverish: her eyes closed, her mouth closed, her brows drawn, her "
                "face flushed with drops of sweat on her brow, one hand resting on the blanket. No tears." + SAME_E, 1152, 768),
            job("ermyn_bed_plead", "ermyn_bed", "Draw this same young woman in the same wooden box-bed under the same grey blanket, propped "
                "up on one elbow, but now her face is gentle and pleading, her brows raised in pity, not angry, and she stretches her "
                "other arm out to the left with an open hand, her mouth open as she speaks, looking to the left. Her face is flushed "
                "with fever. No tears." + SAME_E, 1152, 768),
            job("fell_alert", "fell_lie", "Draw this same dog lying on its belly seen from the side, large in the picture, but now with its "
                "head raised high and alert, ears pricked, staring ahead, its lips drawn back a little in a low growl." + SAME_F, 1152, 768),
            job("fell_leap", "fell_stand", "Draw this same dog seen from the side, large in the picture, leaping forward through the air with its front legs "
                "stretched out and its hind legs pushing off, its jaws wide open showing its teeth, snarling, ears laid back." + SAME_F,
                1152, 768),
        ],
        [
            job("ragnald_talk", "ragnald", "Draw this same man standing in three-quarter view turned to the left, his chin lifted proudly, "
                "both hands gripping his sword-belt, his mouth open as he speaks, his face cold and hard, looking to the left." + SAME_M),
            job("ragnald_order", "ragnald", "Draw this same man standing in three-quarter view turned to the left, pointing straight ahead "
                "to the left with his outstretched arm and finger as he gives a command, his other hand on his sword-belt, his mouth "
                "open, his face grim." + SAME_M),
            job("ragnald_cup", "ragnald", "Draw this same man standing in three-quarter view turned to the right, holding up a small golden "
                "cup in his raised right hand and looking at it with a thin satisfied smile, his mouth closed, his other hand resting "
                "on his sword hilt." + SAME_M),
            job("odric_mule", "odric", "Draw this same old man riding a small brown mule, seen from the side in three-quarter view, the mule "
                "standing still and facing left. He sits in the saddle a little stooped with both hands folded on the pommel, smiling "
                "mildly, looking to the left, his mouth closed; the keys and the little black horn box hang at his girdle. The whole "
                "mule with its four legs and long ears and the whole rider are visible. Keep exactly the same person: the same face, "
                "white hair and beard, the same grey gown, and exactly the same drawing style, ink line work, hatching and colouring. "
                "He has exactly two arms and two hands; the mule has exactly four legs. Plain cream paper background, no text."),
            job("soldier_b", "soldier", "Draw a different soldier in the same uniform and the same drawing style: a younger, thinner man of "
                "twenty-five with a narrow face and a short brown beard, wearing a mail hood instead of the helmet, the same shirt of "
                "mail and grey surcoat with the black tower emblem, standing in three-quarter view turned to the left, holding a "
                "burning pine torch high in one hand and resting the other hand on his sword hilt. Keep exactly the same drawing style, "
                "ink line work, hatching and colouring." + TWO + PAPER),
            job("soldier_c", "soldier", "Draw a different soldier in the same uniform and the same drawing style: a big heavy man of fifty "
                "with a grey moustache, wearing the same round iron helmet, shirt of mail and grey surcoat with the black tower emblem, "
                "standing in three-quarter view turned to the left and leaning on a long spear held upright in both hands. No torch. "
                "Keep exactly the same drawing style, ink line work, hatching and colouring." + TWO + PAPER),
            job("soldier_club", "soldier", "Draw this same soldier seen from the side, turned to the left, swinging a thick wooden club "
                "down with both hands raised above his head, his body twisting into the blow, his teeth clenched. No torch." + SAME_M),
            job("soldier_hit", "soldier", "Draw this same soldier seen from the side, turned to the left, staggering backwards and bent "
                "over in pain, clutching his wounded right forearm with his left hand, his mouth open in a cry, a dark stain on his "
                "sleeve. No torch." + SAME_M),
            job("rider_ermyn", ["soldier", "ermyn"], "Draw the soldier from Picture 1 riding a dark brown horse, seen from the side, the "
                "horse walking to the right. In front of him on the saddle he holds the young woman from Picture 2 with one arm: she is "
                "wrapped in a long grey cloak over her green dress, her long black braid hanging down, her bare feet showing; she is "
                "pale and feverish, and she turns her head back to the left over his arm with frightened eyes. The whole horse with "
                "its four legs and both riders are visible. Keep both people exactly as they are in the pictures: the same faces, hair, "
                "clothes and colours, and exactly the same drawing style, ink line work and hatching. Each person has exactly two "
                "arms and two hands. Plain cream paper background, no text.", 1056, 704, ref_area=262144),
        ],
    ],
    # Cảnh s1-2, đợt hai: thêm hai người lính khác mặt cho đoàn người đỡ lặp mặt, và vẽ lại Ermyn ngủ (bản đầu vẫn chống
    # tay). Các bản mẫu là bản vẽ của đợt s1-2-poses. Khẩu hình miệng của s1-2 không cần model vẽ: tools/comic_mouths.py
    # bẻ ra từ chính bản vẽ.
    "s1-2-fix": [
        [
            job("soldier_d", "soldier", "Draw a different soldier in the same uniform and the same drawing style: a stocky man of "
                "thirty-five with a round ruddy face and a thick black beard, wearing a wide-brimmed iron kettle hat instead of the "
                "round helmet, the same shirt of mail and grey surcoat with the black tower emblem, standing in three-quarter view "
                "turned to the left, holding a burning pine torch up in one raised hand, his other arm hanging at his side. The "
                "flame is bright orange and yellow, with no smoke and no glow or halo around it. Keep exactly the same drawing "
                "style, ink line work, hatching and colouring." + TWO + PAPER),
            job("soldier_e", "soldier", "Draw a different soldier in the same uniform and the same drawing style: a tall lanky youth "
                "of nineteen with a clean-shaven freckled face and straw-coloured hair showing under a close-fitting brown leather "
                "cap, the same shirt of mail and grey surcoat with the black tower emblem, standing in three-quarter view turned "
                "to the left, holding a burning pine torch out in front of him at shoulder height in one hand, a round wooden "
                "shield on his other arm. The flame is bright orange and yellow, with no smoke and no glow or halo around it. Keep "
                "exactly the same drawing style, ink line work, hatching and colouring." + TWO + PAPER, seed=11),
            job("ermyn_bed_sleep2", "ermyn_bed", "Draw this same young woman in the same wooden box-bed, but change her pose "
                "completely: she now lies flat on her back, fully lying down, the back of her head sunk deep into the pillow and her "
                "face turned up and a little toward the viewer, fast asleep: both eyes closed, her mouth closed, her brows slightly "
                "drawn, her cheeks flushed with fever and drops of sweat on her forehead. Both arms lie at her sides on top of the "
                "grey blanket, which covers her up to the chest. She is not sitting up and she is not leaning on her elbow or her "
                "hand. No tears." + SAME_E, 1152, 768, seed=11),
        ],
    ],
    # Cảnh s2-1 (rạng đông: Gerwin tỉnh dậy trên ngưỡng cửa, nhà trống, lên đường vào rừng). Một vòng: mọi dáng của Gerwin
    # vẽ theo tấm mẫu gerwin_hurt. Ba bản khó (hai nhân vật chạm nhau, tay ôm đầu, tay cầm dao tì vào cột) vẽ thêm bản _b
    # với hạt giống khác để chọn.
    "s2-1-poses": [
        [
            job("gerwin_fell", ["gerwin_hurt", "fell_sit"], "Draw the man from Picture 1 crouching down on his heels beside the "
                "dog from Picture 2, both seen from the side. The man is on the left and turned to the right; his right hand "
                "rests on the back of the dog's neck with his fingers in its fur, and his left forearm rests on his knee. His "
                "face is sad but gentle, his eyes lowered to the dog, his mouth slightly open as he speaks softly. The big "
                "shaggy dog sits on the right, turned to the left, looking up into the man's face with its ears pricked; "
                "sitting, its head is as high as the crouching man's shoulder." + HURT + " Keep both exactly as they are in the "
                "pictures: the man's face, short yellow hair, clothes and colours, the dog's shaggy grey and white coat and red "
                "collar, and exactly the same drawing style, ink line work, hatching and colouring. The man has exactly two "
                "arms and two hands; the dog has exactly four legs and one tail. Plain cream paper background, both whole "
                "figures visible, no text.", 1024, 768, ref_area=262144),
            job("gerwin_wake", "gerwin_hurt", "Draw this same man sitting on the ground, seen from the side in three-quarter view "
                "and turned to the right. He has just come to his senses after a blow on the head: he sits slumped, leaning "
                "back as if against a wall behind him (do not draw the wall), one leg stretched out in front of him and the "
                "other knee drawn up, one hand pressed to the side of his head above the ear, the other hand flat on the ground "
                "beside him. His eyes are squeezed half shut and his teeth clenched in pain, his face pale and drawn, his mouth "
                "closed." + HURT + SAME_G, 928, 928),
            job("gerwin_gone", "gerwin_hurt", "Draw this same man standing in three-quarter view turned to the right, his shoulders "
                "slumped and his head a little bowed, his right hand half raised in front of him, open and empty with the palm "
                "up, his left arm hanging loosely at his side. His face is stricken and hollow, his brows drawn up in grief, "
                "his eyes looking ahead to the right, his mouth slightly open as he speaks in a low broken voice." + HURT + SAME_G),
            job("gerwin_notch", "gerwin_hurt", "Draw this same man standing seen from the side, turned to the left, cutting a notch "
                "into a thick weathered wooden door-post that rises straight up at the left edge of the picture from the bottom "
                "edge to the top edge. His right hand holds a small plain knife with its blade pressed against the post at the "
                "height of his chest, and his left hand is laid flat on the post a little higher. Above the knife a long row of "
                "small notches, one above another, is cut into the post. His head is slightly bowed, his eyes on the blade, his "
                "jaw set hard, his mouth slightly open as he speaks low." + HURT + SAME_G),
            job("gerwin_plan", "gerwin_hurt", "Draw this same man kneeling on one knee on the ground, seen from the side in "
                "three-quarter view and turned to the right, holding a thin short stick in his right hand with its tip touching "
                "the ground in front of him, his left hand resting on his raised knee. His head is lifted and he looks ahead to "
                "the right into the distance, his jaw firm and his look resolved, his mouth slightly open as he speaks." + HURT
                + SAME_G, 928, 928),
            job("gerwin_kneel", "gerwin_hurt", "Draw this same man kneeling on one knee on the ground, seen from the side and turned "
                "to the right, leaning forward and reaching down with his right hand to touch the ground in front of him with "
                "two fingers, his left forearm resting on his raised knee. His head is bowed and he looks down at the ground "
                "with a cold searching frown, his mouth closed." + HURT + SAME_G, 928, 928),
            job("gerwin_axe_walk", "gerwin_hurt", "Draw this same man seen from the side, walking to the right with a long steady "
                "stride, carrying a long-handled wood-axe on his right shoulder with his right hand holding the end of the "
                "handle and the iron axe-head behind his shoulder; his left arm swings at his side and his blue cloak lifts a "
                "little behind him. His jaw is set and he looks straight ahead to the right, his mouth closed." + HURT + SAME_G),
            job("gerwin_axe", "gerwin_hurt", "Draw this same man standing in three-quarter view turned to the right, holding a "
                "long-handled wood-axe across his body in both hands, one hand near the worn iron axe-head and the other near "
                "the end of the handle, weighing it. He looks down at the axe with a grim, rueful face, his mouth closed." + HURT
                + SAME_G),
            job("fell_nuzzle", "fell_stand", "Draw this same dog standing, seen from the side and turned to the right, large in the "
                "picture, but now with its head lowered right down to the ground, sniffing at the ground just in front of its "
                "front paws, its tail hanging low." + SAME_F, 1152, 768),
            job("fell_limp", "fell_stand", "Draw this same dog seen from the side, large in the picture, walking slowly to the "
                "right and limping: it holds its left hind paw lifted off the ground, and its head, ears and tail hang low." + SAME_F,
                1152, 768),
            job("bg_room_cold", "bg_room", "Show this exact same room at cold grey dawn with the fire dead: the same stone walls, "
                "roof beams, stone hearth, wooden bed, stool and stone floor in exactly the same positions. There is no fire, no "
                "flame and no glow anywhere: the hearth holds only a low heap of cold grey ash and two burnt black logs, and the "
                "inside of its arch is dark. The whole room is dim and cold, lit only by weak blue-grey daylight; no warm "
                "light and no orange anywhere. The bed is empty, its grey blanket thrown back in a heap." + NIGHT, 1280, 720),
            job("bg_tracks", "bg_door", "Draw a different view in the same place and the same drawing style: the ground in front of "
                "this cottage at dawn on a frosty morning, seen from standing height looking forward and down, so that short "
                "grass white with hoar frost fills the whole picture and there is no sky, no horizon and no building. The grass "
                "is trampled and churned by many horses: a broad trail of deep crescent-shaped hoof-prints, dark against the "
                "white frost, leads away from the lower left corner to the upper right corner of the picture. In the lower "
                "left, on the trampled grass, lies a dark brown stain of dried blood the size of a hand. Cold blue-grey light." + NIGHT,
                1280, 720),
            job("bg_byre", "bg_door", "Draw the back of this same grey field-stone cottage at dawn on a frosty morning. Built against "
                "its rough stone wall is a low lean-to byre with a grass turf roof and a rough plank door standing open on a "
                "dark inside; beside the door stand a chopping block and a pile of split firewood. The byre is at the left side "
                "of the picture and is cut off by the left edge. The right half of the picture is open flat ground, short grass "
                "white with frost, with a dark wood far behind under a pale grey sky turning pink at the horizon. Cold blue-grey "
                "light, no sun." + NIGHT, 1280, 720),
            job("bg_wood", "bg_yard", "Draw a different view near this same place in the same drawing style: the edge of the "
                "clearing at sunrise, where the wood begins. On the right half of the picture stand the first great beech trees "
                "of the wood: tall smooth grey trunks close together with bare branches, a few dark holly bushes between them, "
                "and deep shadow further in. The left half is open flat ground, short grass white with frost. The red-gold sun "
                "has just risen behind the trees and its low light comes through the trunks from the right, throwing long blue "
                "shadows of the trunks across the frosty grass toward the left; the sky is pale gold and pink. No cottage and "
                "no well." + NIGHT, 1280, 720),
        ],
    ],
}


def again(run, name, seed=11, tag="b"):
    """Một bản vẽ của đợt `run` vẽ lại với hạt giống khác (tên thêm đuôi _b): để có hai bản mà chọn."""
    j = next(j for rnd in RUNS[run] for j in rnd if j["out"] == name)
    return dict(j, out=f"{name}_{tag}", seed=seed)


RUNS["s2-1-poses"][0] += [again("s2-1-poses", n) for n in ("gerwin_fell", "gerwin_wake", "gerwin_notch")]
# Đợt thứ hai của s2-1 (chạy song song với đợt trên, là một phiên bản khác của cùng kernel): phông khổ dọc 9:16 cho ba chỗ
# mới (dấu vó ngựa, chuồng bò sau nhà, bìa rừng sồi) và tấm bản đồ Gerwin vạch trên sương; Gerwin gọt vết khía với con dao
# giơ ngang tầm mắt (các vết khía của s1-1 bắt đầu từ ngang đầu người: gọt vết trên cùng thì tay phải giơ cao, bản vẽ ở đợt
# trên lại để dao ngang ngực); dáng Gerwin chống tay nhổm dậy; bản thứ hai của ba dáng nữa.
RUNS["s2-1-more"] = [[
    job("bg_tracks_p", "bg_door", "Draw a different view in the same place and the same drawing style, as a tall upright "
        "picture: the ground in front of this cottage at dawn on a frosty morning, seen from standing height looking forward and "
        "down, so that short grass white with hoar frost fills the whole picture and there is no sky, no horizon and no "
        "building. The grass is trampled and churned by many horses: a broad trail of deep crescent-shaped hoof-prints, dark "
        "against the white frost, starts at the bottom edge of the picture and leads away up the picture to the top right "
        "corner, the prints growing smaller with distance. Near the bottom of the picture, beside the trail, a dark brown "
        "stain of dried blood the size of a hand lies on the trampled grass. Cold blue-grey light." + NIGHT, 720, 1280),
    job("bg_wood_p", "bg_yard", "Draw a different view near this same place in the same drawing style, as a tall upright "
        "picture: the edge of the clearing at sunrise, where the great wood begins. Tall smooth grey beech trunks with bare "
        "branches rise through the whole height of the right half of the picture, standing close together, with a few dark "
        "holly bushes between them and deep shadow further in. The left half of the picture and its whole bottom third are "
        "open flat ground, short grass white with frost. The red-gold sun has just risen behind the trees and its low light "
        "comes through the trunks from the right, throwing long blue shadows of the trunks across the frosty grass toward "
        "the lower left; the sky above the open ground is pale gold and pink. No cottage and no well." + NIGHT, 720, 1280),
    job("bg_byre_p", "bg_door", "Draw the back of this same grey field-stone cottage at dawn on a frosty morning, as a tall "
        "upright picture. Built against its rough stone wall is a low lean-to byre with a grass turf roof white with frost and "
        "a rough plank door standing open on a dark inside; beside the door stand a chopping block and a pile of split "
        "firewood. The cottage wall and the byre stand in the middle band of the picture, seen from straight in front. The "
        "bottom third of the picture is open flat ground, short grass white with frost. The top third is a pale grey sky "
        "turning pink near the horizon, with a dark line of woods far away behind the roof. Cold blue-grey light, no sun." + NIGHT,
        720, 1280),
    job("bg_map", "bg_yard", "Draw a close view looking straight down at flat ground covered with white hoar frost and short "
        "frosted grass, as a tall upright picture in the same drawing style. Scratched through the frost with the point of a "
        "stick, showing as dark lines of bare earth, is a simple map: near the bottom a small square house; near the top a "
        "small tower standing on a hill; between them, in the middle, a cluster of small scratched fir-tree shapes that stands "
        "for a wood. One long line runs from the house in a wide curve round the left side of the wood and up to the tower. A "
        "second line runs straight from the house up through the middle of the wood to the tower. The lines are rough, uneven "
        "and hand-scratched. Cold blue-grey light." + NIGHT, 720, 1280),
    job("gerwin_notch_hi", "gerwin_hurt", "Draw this same man standing seen from the side, turned to the left, close to a thick "
        "weathered wooden door-post that rises straight up at the left edge of the picture from the bottom edge to the top "
        "edge. His right hand is raised to the level of his eyes and holds a small plain knife with its blade pressed against "
        "the post; his left hand is laid flat on the post at the height of his chest. Below the knife a long row of small "
        "notches, one below another, runs down the post. His head is level, his eyes on the blade, his jaw set hard, his "
        "mouth slightly open as he speaks low." + HURT + SAME_G),
    job("gerwin_rise", "gerwin_hurt", "Draw this same man half lying on the ground on his side, seen from the side, with his "
        "head at the right of the picture and his feet at the left, raising himself on one elbow. His other hand is pressed to "
        "the side of his head above the ear. His eyes are half open and dazed, his brow is knotted with pain, his mouth "
        "closed. His blue cloak lies crumpled under him." + HURT + SAME_G, 1152, 768),
    again("s2-1-poses", "gerwin_gone"), again("s2-1-poses", "gerwin_plan"), again("s2-1-poses", "gerwin_axe_walk"),
]]


# Cảnh s2-2 (chập tối ngày thứ hai, thành Greyhallow, căn buồng trên tháp): hai đợt chạy song song.
# s2-2-house: phông thành, buồng tháp, cầu thang; Ragnald, Odric, lính cưỡi ngựa.
# s2-2-bower: Ermyn khoác áo xám, cậu bé Wulfric trong giường, các hình đôi bên giường.
SAME_K = (" Keep exactly the same person: the same young smooth face of a twenty-year-old, the same long black braid, the same "
          "clothes and colours, and exactly the same drawing style, ink line work, hatching and colouring. She has exactly two "
          "arms and two hands." + PAPER)
SAME_W = (" Keep exactly the same boy, the same pillow, the same fur coverlet and the same bed, and exactly the same drawing "
          "style, ink line work, hatching and colouring. The boy has exactly two arms and two hands. Plain cream paper "
          "background, no text.")
BOWER = ("a round chamber high in an old stone tower: curved grey stone walls, a floor of stone flags strewn with rushes, a "
         "dark beamed ceiling")
PAIR = (" Draw both people whole and separate, each with exactly two arms and two hands, both in exactly the same drawing style, "
        "ink line work, hatching and flat colouring as the pictures. Plain cream paper background, no text.")
RUNS["s2-2-house"] = [
    [
        job("bg_bower", "bg_room", "Draw a different room in the same drawing style: " + BOWER + ". Against the wall on the right "
            "side of the picture stands a great carved oak bed seen from its long side, with four posts, a wooden canopy and heavy "
            "dark green curtains drawn back, a white pillow at its right end and a brown fur coverlet; the bed is empty. In the "
            "middle of the back wall are two tall narrow arched windows with a dark red dusk sky outside. In front of the windows "
            "stands an iron brazier on three legs, heaped with glowing red coals. A low three-legged wooden stool stands beside "
            "the bed. The left side of the room is empty floor and bare wall. Dim light, warm red near the brazier." + NIGHT,
            1280, 720),
        job("bg_bowerdoor", "bg_door", "Draw a different place in the same drawing style, as a tall upright picture: the inside of "
            + BOWER + ", looking straight at its door. In the right half of the picture is a pointed stone archway with a heavy "
            "iron-bound oak door standing open inward against the wall; through the archway a dark turning stone stair can be seen "
            "going down. The left half is bare curved stone wall. The bottom third of the picture is empty stone floor with a few "
            "rushes. Dim evening light, a warm red glow of coals falling on the wall from the left." + NIGHT, 720, 1280),
        job("bg_stair", "bg_room", "Draw a different place in the same drawing style, as a tall upright picture: a narrow turning "
            "stone stair inside an old round tower, seen from a few steps above looking down and across: worn wedge-shaped steps "
            "curve down from the upper left of the picture to the lower right round a thick stone pillar, the rough curved wall "
            "behind them. A broad worn step in the lower middle of the picture is empty. Very dark, blue-grey shadow, no lamp, no "
            "torch and no window." + NIGHT, 720, 1280),
        job("bg_gate", "bg_yard", "Draw a different place in the same drawing style, as a tall upright picture: the cobbled yard "
            "of a grim old castle at dusk, seen from low down. At the right side stands a stone gatehouse with a wide open oak "
            "gate; behind and above it, in the upper half of the picture, a tall square grey stone tower rises against a dark "
            "cloudy sky with a band of dull red at the horizon, two narrow windows near its top glowing red, and a plain black "
            "banner streaming from its roof in the wind. The curtain wall runs away to the left. The bottom third of the picture "
            "is empty cobblestones. Cold grey dusk light. No cottage, no well, no trees." + NIGHT, 720, 1280),
        job("ragnald_bag", "ragnald", "Draw this same man standing in three-quarter view turned to the left, his right hand resting "
            "on a small brown leather bag that hangs at the front of his belt, his other hand on his sword hilt, his jaw hard, his "
            "eyes narrowed and cold, his mouth open as he speaks, looking to the left." + SAME_M),
        job("ragnald_hope", "ragnald", "Draw this same man standing in three-quarter view turned to the left, a small brown leather "
            "bag hanging at the front of his belt, his arms loose, one hand half open in front of him; his brows are raised and "
            "his eyes are warm and anxious with a father's hope, his mouth slightly open as he speaks, looking to the left." + SAME_M),
        job("ragnald_ride", ["ragnald", "rider_ermyn"], "Draw the man from Picture 1 riding alone on a black horse, seen from the "
            "side, the horse walking to the left like the horse in Picture 2. He sits upright and rigid in the saddle, both hands "
            "on the reins, his long black cloak blown back behind him, looking ahead to the left, his mouth closed. The whole horse "
            "with its four legs, head and tail and the whole rider are visible. Keep exactly the same man, with the same face, "
            "short black hair, black beard and black surcoat with the grey tower, and exactly the same drawing style, ink line "
            "work, hatching and colouring. He has exactly two arms; the horse has exactly four legs. Plain cream paper background, "
            "no text.", 1024, 960),
        job("soldier_ride", ["soldier", "rider_ermyn"], "Draw the soldier from Picture 1 riding alone on a dark grey horse, seen from "
            "the side, the horse walking to the left like the horse in Picture 2. He holds the reins in one hand and an upright "
            "spear in the other, no torch, wearing a dark cloak, looking ahead to the left. The whole horse with its four legs, "
            "head and tail and the whole rider are visible. Keep exactly the same drawing style, ink line work, hatching and "
            "colouring. He has exactly two arms; the horse has exactly four legs. Plain cream paper background, no text.", 1024, 960),
        job("odric_lamp", "odric", "Draw this same old man walking, seen in three-quarter view turned to the left, holding up a small "
            "round horn lantern with a warm yellow light in his right hand by its ring, and carrying a small plain drinking cup "
            "made of yellow cow horn in his left hand, smiling gently, his mouth closed, looking to the left; the keys and the "
            "little black horn box hang at his girdle." + SAME_M),
        job("odric_offer", "odric", "Draw this same old man seen from the side turned to the left, bending forward from the waist and "
            "holding out a small plain drinking cup made of yellow cow horn in his right hand to someone lower down at the left; "
            "his left hand rests on the little black horn box at his girdle. He smiles kindly like a grandfather, his eyes "
            "crinkled, his mouth open as he speaks, looking down to the left." + SAME_M),
        job("odric_proud", "odric", "Draw this same old man standing in three-quarter view turned to the left, leaning a little "
            "forward, one hand resting on the bunch of iron keys at his girdle and the other laid on his own breast, smiling "
            "proudly with crinkled eyes, his mouth open as he speaks, looking to the left." + SAME_M),
        job("odric_stair", "odric", "Draw this same old man standing still in three-quarter view turned to the left, holding up a "
            "small round horn lantern with a warm yellow light beside his face in his right hand, his left hand hanging down. He "
            "is not smiling: his face is still, cold and watchful, his eyes narrowed, his mouth closed, looking up to the left. The "
            "keys and the little black horn box hang at his girdle." + SAME_M),
        job("odric_box", "odric", "Draw a large close-up of the waist of this same old man, filling the picture from his chest to his "
            "thighs, without his head: his grey wool gown and leather girdle with the bunch of iron keys, and his left hand holding "
            "a little black horn box that hangs from the girdle on a thong, the thumb rubbing its lid. Only this one hand is "
            "visible, with exactly five fingers. Keep exactly the same drawing style, ink line work, hatching and colouring. Plain "
            "cream paper background, no text.", 768, 1024),
    ],
    [
        job("bg_bower_night", "bg_bower", "Show this exact same room late at night: the same walls, windows, bed, curtains, stool and "
            "brazier in exactly the same positions. The sky in the windows is black with a few stars. The only light is the deep "
            "red glow of the coals in the brazier; the rest of the room is in dark blue-black shadow." + NIGHT, 1280, 720),
    ],
]
RUNS["s2-2-bower"] = [
    [
        job("ermyn_cloak", "ermyn", "Draw this same young woman standing barefoot in three-quarter view turned to the right, wrapped "
            "in a plain grey wool cloak that is much too large for her and trails on the ground, the hood lying back on her "
            "shoulders, over the same green dress. One hand clutches the cloak shut at her throat. She is ill with fever: her face "
            "is pale with flushed cheeks and a few drops of sweat on her brow, her eyes tired, bitter and wary, her mouth closed, "
            "looking to the right." + SAME_K),
        job("wulfric_bed", "ermyn_bed", "Draw a different person in this same kind of bed in exactly the same drawing style: a thin "
            "sickly boy of eight with a very white face, great dark eyes, and fine straight pale flaxen-yellow hair, in a loose "
            "white linen shirt, sitting propped up against a big white pillow at the right side of the picture, facing left. A "
            "thick brown fur coverlet covers him to the waist and hangs down over the front of the bed; his thin hands lie on "
            "the fur. The bed is a carved dark oak bed seen from its long side, with a dark green curtain gathered behind the "
            "pillow. His mouth is closed and he looks to the left, weak but curious. The woman is gone; there is only the boy. "
            "He has exactly two arms and two hands. Realistic child proportions, fine precise ink lines, hatching, muted colours. "
            "Plain cream paper background, no text.", 1152, 768),
    ],
    [
        job("ermyn_walk", "ermyn_cloak", "Draw this same young woman seen from the side, walking slowly and unsteadily to the right, "
            "barefoot, bent a little forward and shivering, one hand clutching the grey cloak shut at her throat, the other hand "
            "held out a little for balance, her mouth closed, her tired eyes looking ahead to the right." + SAME_K),
        job("ermyn_cold", "ermyn_cloak", "Draw this same young woman standing straight in three-quarter view turned to the right, her "
            "head high and her chin raised, one hand holding the grey cloak shut at her throat, her other arm hanging under the "
            "cloak, her face cold and proud, her eyes steady, her mouth open as she speaks, looking to the right." + SAME_K),
        job("ermyn_tell", "ermyn_cloak", "Draw this same young woman standing straight in three-quarter view turned to the right, the "
            "grey cloak hanging open from her shoulders, both hands clasped together at her waist, her face grave, bitter and "
            "steady, her mouth open as she speaks, looking to the right." + SAME_K),
        job("ermyn_stool", "ermyn_cloak", "Draw this same young woman sitting upright on a low three-legged wooden stool in three-quarter "
            "view turned to the right, the grey cloak around her shoulders with the hood back, both hands folded in her lap, bare "
            "feet on the ground, her face smooth and still, her eyes cold and steady, her mouth closed, looking to the right." + SAME_K),
        job("ermyn_smell", "ermyn_cloak", "Draw this same young woman sitting on a low three-legged wooden stool in three-quarter view "
            "turned to the right, leaning forward with her head tilted, nostrils flared as if she smells something, her eyes "
            "narrowed, suspicious and unsure, her mouth closed, both hands in her lap, looking to the right." + SAME_K),
        job("wulfric_ask", "wulfric_bed", "Change only the boy's face and one hand: he looks up to the left at someone standing beside "
            "the bed, with a small worried frown, his mouth open as he asks a question, one thin hand lifted a little from the "
            "fur coverlet." + SAME_W, 1152, 768),
        job("wulfric_sleep", "wulfric_bed", "Draw this same boy in the same bed, now lying back asleep on the pillow, his eyes closed, "
            "his mouth a little open, his head turned toward the viewer, the fur coverlet drawn up to his chest, one small hand "
            "lying loose on it." + SAME_W, 1152, 768),
        job("touch_awake", ["ermyn_cloak", "wulfric_bed"], "Draw a close picture of these two people together: the boy from Picture 2 "
            "lies back on the white pillow at the right in the same bed under the brown fur coverlet, looking up with great wide "
            "dark eyes; the young woman from Picture 1 in her grey cloak sits at the left, bending over him, and lays the flat palm "
            "of her right hand on his breast over the open white shirt. Her head is bowed, her eyes lowered, her brow puzzled as if "
            "she listens, her mouth closed." + PAIR, 1152, 896),
        job("touch_sleep", ["ermyn_cloak", "wulfric_bed"], "Draw a close picture of these two people together: the boy from Picture 2 "
            "lies asleep on his back on the white pillow at the right in the same bed under the brown fur coverlet, his eyes "
            "closed; the young woman from Picture 1 in her grey cloak sits at the left, bending over him, the flat palm of her "
            "right hand on his breast over the open white shirt, her other hand gripping her cloak. Her face is hard and shocked, "
            "her eyes wide, staring at the boy's face, her lips pressed thin." + PAIR, 1152, 896),
        job("posset", ["odric", "wulfric_bed"], "Draw a close picture of these two people together: the boy from Picture 2 sits "
            "propped on the white pillow at the right in the same bed under the brown fur coverlet and drinks from a small cup "
            "made of yellow cow horn; the old man from Picture 1 in his grey gown stands at the left, bending over him, and holds "
            "the cup to the boy's lips with one hand, his other hand resting on the little black horn box at his girdle. The old "
            "man smiles calmly with his mouth closed, looking at the boy." + PAIR, 1152, 896),
    ],
]
# bản thứ hai của những tấm khó (hình đôi, người cưỡi ngựa), vẽ sau cùng
RUNS["s2-2-house"][1] += [again("s2-2-house", n) for n in ("ragnald_ride", "odric_offer", "bg_bower")]
RUNS["s2-2-bower"].append([again("s2-2-bower", n) for n in ("touch_awake", "touch_sleep", "posset", "ermyn_walk")])


# s2-2-bower2: vẽ lại sau khi soát đợt s2-2-bower. Wulfric của đợt trước mặt trắng như giấy, nét khác các bản vẽ khác, nên vẽ lại từ
# chính đứa trẻ của s1-1 (cùng một nét); Ermyn đứng nói vẽ từ tấm ngồi ghế (tấm đạt nhất: mặt tĩnh, không nước mắt), vì từ tấm
# khoác áo thì ra mặt khóc và thừa tay. Các cảnh chạm tay, cho uống vẽ rời từng người rồi mới ghép lúc dựng: bản vẽ đôi hay sai người.
SAME_C = (" Keep exactly the drawing style of the pictures: the same fine ink lines, the same naturalistic face with small "
          "realistic eyes, hatching and flat colouring. His skin is pale but a natural warm flesh colour, not white paper. The boy "
          "has exactly two arms and two hands. Plain cream paper background, no text.")
SAME_WB = (" Keep exactly the same boy with the same face and hair, the same pillow, coverlet and bed, and exactly the same drawing "
           "style, ink line work, hatching and colouring. He has exactly two arms and two hands. Plain cream paper background, no "
           "text.")
INBED = ("Put the boy from Picture 1 into the bed of Picture 2 instead of the woman. The woman is gone. He is a thin sickly boy of "
         "eight with the same face as in Picture 1, but his hair is pale flaxen blond and there are faint shadows under his eyes. He "
         "wears the same cream linen shirt. ")
RUNS["s2-2-bower2"] = [
    [
        job("wulfric_bed", ["child", "ermyn_bed"], INBED + "He half sits, half lies in the bed with his back against the big white "
            "pillow, facing right in three-quarter view, and a thick brown fur coverlet instead of the grey blanket covers him up to "
            "the waist; his two thin hands lie on the fur. His mouth is closed and he looks to the right, weak but curious." + SAME_C,
            1152, 768),
        job("wulfric_bed_b", ["child", "ermyn_bed"], INBED + "He half sits, half lies in the bed with his back against the big white "
            "pillow, facing right in three-quarter view, and a thick brown fur coverlet instead of the grey blanket covers him up to "
            "the waist; his two thin hands lie on the fur. His mouth is closed and he looks to the right, weak but curious." + SAME_C,
            1152, 768, seed=23),
        job("wulfric_sleep", ["child", "ermyn_bed"], INBED + "He lies asleep on his back, his head sunk in the middle of the big white "
            "pillow, his face turned up and a little toward the viewer, his eyes closed, his lips slightly parted. A thick brown fur "
            "coverlet instead of the grey blanket covers him up to the ribs; one small hand lies loose on the fur." + SAME_C, 1152, 768),
        job("ermyn_tell", "ermyn_stool", "Draw this same young woman standing up straight instead of sitting, seen in the same "
            "three-quarter view turned to the right; there is no stool. Her two arms hang down and her two hands are folded together in "
            "front of her belt. Her face is grave, cold and steady, her chin raised, her mouth open as she speaks, looking to the "
            "right. No tears and no sweat." + SAME_K),
        job("ermyn_cold", "ermyn_stool", "Draw this same young woman standing up straight instead of sitting, seen in the same "
            "three-quarter view turned to the right; there is no stool. The grey cloak is closed all round her body and hides her left "
            "arm; only her right hand is visible, holding the edges of the cloak together at her breast. Her face is proud and cold, "
            "her chin raised, her mouth open as she speaks, looking to the right. No tears and no sweat." + SAME_K),
        job("ermyn_touch", "ermyn_stool", "Draw this same young woman sitting on the same stool in the same view, but leaning forward "
            "to the right, her head bowed, and stretching her right arm out in front of her to the right and a little down, the palm "
            "of the hand flat and turned down as if it lay on something low; her other hand rests in her lap. Her eyes are lowered to "
            "her outstretched hand, her brow is puzzled as if she listens, her mouth closed. No tears and no sweat." + SAME_K),
        job("ermyn_smell", "ermyn_stool", "Draw this same young woman sitting on the same stool in the same view, but leaning a little "
            "forward with her head tilted, her eyes narrowed, suspicious and unsure, looking down to the right, her nostrils flared, "
            "her mouth closed, both hands in her lap. No tears and no sweat." + SAME_K),
        job("ermyn_know", "ermyn_stool", "Draw this same young woman sitting on the same stool in the same view, but leaning forward "
            "to the right and stretching her right arm out in front of her to the right and a little down, the palm of the hand flat "
            "and turned down as if it lay on something low; her other hand grips the edge of her cloak. Her head is up, her face hard "
            "and shocked, her eyes wide and fixed, her lips pressed thin. No tears and no sweat." + SAME_K),
    ],
    [
        job("wulfric_ask", "wulfric_bed", "Change only the boy's face: he looks up to the right at someone standing beside the bed, "
            "with a small worried frown, his mouth open as he asks a question." + SAME_WB, 1152, 768),
        job("wulfric_up", "wulfric_bed", "Change only the boy's face and position a little: he lies back with his head on the pillow, "
            "his face turned up to the right, his eyes wide open and curious, his mouth closed, and both hands lie on the fur "
            "coverlet." + SAME_WB, 1152, 768),
        job("wulfric_drink", "wulfric_bed", "Change only the boy's face: he drinks from a small plain cup made of yellow cow horn that "
            "is held to his lips, the rim of the cup at his mouth, his eyes lowered to the cup. No other person and no other hand is "
            "visible; the boy holds the cup with his own right hand." + SAME_WB, 1152, 768),
    ],
]
# s2-2-pairs: các tấm có hai ảnh mẫu của ba đợt trên bị hết bộ nhớ card, vẽ lại với ảnh mẫu nhỏ hơn; kèm vòng khuôn mặt Wulfric.
_find = lambda run, name: next(j for rnd in RUNS[run] for j in rnd if j["out"] == name)
RUNS["s2-2-pairs"] = [[_find("s2-2-bower2", n) for n in ("wulfric_bed", "wulfric_sleep", "wulfric_bed_b")]
                      + [_find("s2-2-house", n) for n in ("ragnald_ride", "soldier_ride")],
                      RUNS["s2-2-bower2"][1]]

# s2-2-last: ba tấm chưa đạt. Odric kể công mà mặt hốt hoảng; cận cảnh hộp sừng lại vẽ hai tay chắp; Ermyn vỡ lẽ mà há miệng kêu.
RUNS["s2-2-last"] = [[
    job("odric_proud", "odric_offer", "Draw this same old man standing upright and relaxed in three-quarter view turned to the left, with "
        "no cup, one hand resting on the bunch of iron keys at his girdle, his other hand laid flat on his own breast. His face is calm, "
        "warm and pleased: a gentle contented smile, soft half-closed eyes with smile wrinkles, smooth brow, his mouth only a "
        "little open as he talks quietly, looking to the left." + SAME_M),
    job("ermyn_know", "ermyn_touch", "Change only the woman's head: she has raised her head and looks straight ahead to the right with a "
        "hard, cold, shocked face, her eyes wide open under drawn brows, her lips pressed firmly together, her mouth closed. Keep her "
        "outstretched arm, her other hand, the cloak, the dress and the stool exactly as they are." + SAME_K),
    job("odric_box", "odric_offer", "Draw a large close-up of this old man's left hand at his girdle, filling the picture: the wrinkled "
        "hand comes from a grey wool sleeve at the right and holds a little black horn box that hangs from the brown leather girdle on a "
        "thong, the thumb resting on its lid; the iron keys hang beside it, and behind is only the grey wool of his gown. One single "
        "hand with exactly five fingers. No head, no cup, no other hand. Keep exactly the same drawing style, ink line work, hatching "
        "and colouring, no text.", 768, 1024),
]]


# Cảnh s2-3 (nửa đêm, thành Greyhallow: Gerwin lẻn vào buồng tháp, Ermyn không chịu bỏ đứa bé, Gerwin bị bắt). Hai đợt chạy song song.
# s2-3-gerwin: Gerwin mang rìu một lưỡi. s2-3-house: hai phông, người gác cổng, Ermyn, Odric, Ragnald, lính, Wulfric khóc.
# Ermyn luôn ở bên trái nhìn sang phải, Gerwin bên phải nhìn sang trái (trừ khi quay ra phía cửa ở bên phải).
AXE = " The axe is the same plain wood-axe in every picture: a long wooden handle with one single steel blade on one side."
SAME_H = (" Keep exactly the same person: the same face, the same short yellow hair with the dark patch of dried blood, the same blue "
          "cloak, clothes and colours, and exactly the same drawing style, ink line work, hatching and colouring. No sword." + TWO + PAPER)
RUNS["s2-3-gerwin"] = [[
    job("gerwin_urge", "gerwin_gone", "Draw this same man standing in the same three-quarter view turned to the left, holding out his "
        "open left hand to someone at the left, his other hand holding a wood-axe low at his side with the blade down. His eyes are "
        "urgent and hopeful, his mouth open as he speaks, looking to the left." + AXE + SAME_H),
    job("gerwin_bitter", "gerwin_gone", "Draw this same man standing stiffly in the same three-quarter view turned to the left, both arms "
        "hanging down, one hand holding a wood-axe low at his side with the blade down. His face is bitter and pained: brows drawn "
        "together, eyes hard, his mouth open as he speaks, looking to the left." + AXE + SAME_H),
    job("gerwin_baffled", "gerwin_gone", "Draw this same man standing in the same three-quarter view turned to the left, his shoulders "
        "dropped, both arms hanging down, one hand holding a wood-axe loosely at his side with the blade down. His face is sad and at "
        "a loss: brows raised in the middle, his mouth closed, looking to the left and a little down." + AXE + SAME_H),
    job("gerwin_crouch", "gerwin_kneel", "Draw this same man crouching on one knee, his body upright, seen in three-quarter view turned "
        "to the right, a wood-axe lying across his raised knee with one hand on its handle, his other hand stretched out low to the "
        "right as if resting on the head of a dog that is not in the picture. His face is tired and tender, his mouth open as he speaks "
        "softly, looking down to the right. No dog." + AXE + SAME_H, 928, 928),
    job("gerwin_bow", "gerwin_axe_walk", "Draw this same man standing still in three-quarter view turned to the right, holding the "
        "wood-axe low at his side with the blade down in one hand, his other hand laid on his own breast, his head bowed respectfully to "
        "someone smaller at the right, his mouth closed, his eyes warm." + AXE + SAME_H),
    job("gerwin_climb", "gerwin_axe_walk", "Draw this same man climbing stairs, seen from behind in three-quarter back view, going up to "
        "the right with one foot on a higher step, holding the wood-axe low in one hand and stretching his other hand out to the side "
        "against a wall; his long blue cloak hangs down his back and he looks up to the right, so that only the edge of his cheek is "
        "seen. Do not draw the wall or the steps." + AXE + SAME_H),
    job("gerwin_freeze", "gerwin_axe_walk", "Draw this same man standing motionless in three-quarter view turned to the right, holding "
        "the wood-axe low at his side with the blade down in one hand, his other arm hanging. His face is startled: eyes wide open, "
        "mouth closed, looking to the right." + AXE + SAME_H),
    job("gerwin_hold", "gerwin_axe_walk", "Draw this same man standing with his feet apart in three-quarter view turned to the right, "
        "holding the wood-axe with both hands across his chest like a bar, ready to block a door. His jaw is set, his eyes blazing, "
        "his mouth closed, looking to the right." + AXE + SAME_H),
    job("gerwin_laydown", "gerwin_kneel", "Draw this same man on one knee, seen in three-quarter view turned to the right, bending down and "
        "laying a wood-axe flat on the ground in front of him at the right with one hand, his other hand open and raised a little to show "
        "it is empty. His head is lowered, his mouth pressed tight, his eyes down." + AXE + SAME_H, 928, 928),
    job("gerwin_held", "gerwin_gone", "Draw this same man standing upright facing the viewer and turned a little to the left, his two arms "
        "held behind his back so that his hands cannot be seen, his chest pushed forward, iron chain fetters round his arms. His face is "
        "proud and desperate, his hair tumbled over his forehead, his mouth closed, looking to the left." + SAME_H),
    job("embrace", ["gerwin_gone", "ermyn_tell"], "Draw the man from Picture 1 and the woman from Picture 2 embracing each other, both "
        "standing, seen from the side, the woman at the left and the man at the right. Her arms are round his neck and her face is "
        "pressed against his shoulder; he holds her tight with his arms round her back, his head bent down to her hair, his eyes closed. "
        "Her grey hood has fallen back and her long black braid hangs down her back; she is barefoot, a head shorter than he is. Keep "
        "both faces, the hair, the clothes and the colours exactly as in the pictures." + PAIR, 768, 1024),
    job("embrace_b", ["gerwin_gone", "ermyn_tell"], "Draw the man from Picture 1 and the woman from Picture 2 embracing each other, both "
        "standing, seen from the side, the woman at the left and the man at the right. Her arms are round his neck and her face is "
        "pressed against his shoulder; he holds her tight with his arms round her back, his head bent down to her hair, his eyes closed. "
        "Her grey hood has fallen back and her long black braid hangs down her back; she is barefoot, a head shorter than he is. Keep "
        "both faces, the hair, the clothes and the colours exactly as in the pictures." + PAIR, 768, 1024, seed=23),
]]
RUNS["s2-3-house"] = [[
    job("ermyn_glad", "ermyn_tell", "Draw this same young woman running barefoot to the right, seen in three-quarter view turned to the "
        "right, both arms stretched out in front of her to embrace someone, her grey cloak and long braid flying behind her, her hood "
        "fallen back from her head. Her face is overjoyed: a wide trembling smile, shining eyes, looking to the right." + SAME_K),
    job("ermyn_beg", "ermyn_tell", "Draw this same young woman standing barefoot in the same three-quarter view turned to the right, "
        "leaning forward and stretching both her open hands out to the right, begging. Her face is frightened and pleading: brows raised, "
        "eyes wide, her mouth open as she cries out, looking to the right." + SAME_K),
    job("ermyn_grief", "ermyn_tell", "Draw this same young woman standing in the same three-quarter view turned to the right, both her "
        "hands clasped tightly together against her breast. Her face is stricken: brows raised in pain, wide wet eyes, one tear on her "
        "cheek, her mouth closed, looking to the right." + SAME_K),
    job("odric_cry", "odric_offer", "Draw this same old man standing upright in three-quarter view turned to the left, starting back in "
        "alarm, holding up a small round horn lantern with a warm yellow light in one raised hand; his other hand is open and empty, "
        "fingers spread, stretched out in front of him to the left. His eyes are wide open, his brows high, his mouth wide open in a "
        "shout. No cup. The keys and the little black horn box hang at his girdle." + SAME_M),
    job("odric_murmur", "odric_offer", "Draw this same old man standing upright in three-quarter view turned to the left, a little stooped, "
        "his two hands folded humbly together in front of his breast. His face is sad and mild with lowered eyelids, his mouth a little "
        "open as he murmurs, looking to the left. No cup. The keys and the little black horn box hang at his girdle." + SAME_M),
    job("ragnald_sword", "ragnald_order", "Draw this same man standing in the same three-quarter view turned to the left, holding a drawn "
        "long sword in one hand low in front of him with the point toward the ground, his other arm hanging at his side, the scabbard "
        "empty. His black hair is loose and tumbled as if roused from sleep. His face is dark with cold fury, his mouth open as he "
        "speaks, looking to the left." + SAME_M),
    job("soldier_grip", "soldier", "Draw this same soldier without any torch, standing in three-quarter view turned to the left, leaning "
        "forward and reaching out to the left with both arms, both his hands closed as if he grips a man by the arm; the man is not in "
        "the picture. His face is grim, his mouth closed, looking to the left. His sword stays in its scabbard at his belt." + SAME_M),
    job("wulfric_cry", "wulfric_bed", "Change only the boy: he sits up straight in the bed away from the pillow, frightened and crying, his "
        "brows raised, tears on his cheeks, his mouth open in a cry, looking to the right, both his hands clutching the fur coverlet in "
        "front of him." + SAME_WB, 1056, 704),
    job("gateward", "odric", "Using exactly the drawing style of this picture, draw a completely different old man: a small, bent castle "
        "gate-keeper of seventy with a bald head, a thin short grey beard and a kind wrinkled weathered face. He wears a patched brown "
        "wool cloak with a hood lying on his shoulders over a dark tunic, a leather belt and old boots. No keys and no horn box. He stands in "
        "three-quarter view turned to the left, looking up to the left at someone taller, touched and afraid, his mouth closed, one hand "
        "stretched out to the left in welcome and the other hand holding a small wooden staff." + TWO + PAPER),
    job("bg_postern", "bg_gate", "Draw a closer place in the same castle in the same drawing style, as a tall upright picture: a high wall "
        "of big grey stones at night with a small low arched doorway in the middle of the right half of the picture; its narrow plank "
        "door stands open inward and behind it is a dark yard. At the right edge of the picture is part of a great shut oak gate. Above "
        "the wall in the upper half of the picture the square tower stands black against the overcast night sky with two narrow windows "
        "glowing red. The bottom third of the picture is trodden earth and a few stones. Dark blue-grey night, no moon, no lamp." + NIGHT,
        720, 1280),
    job("bg_stair_torch", "bg_stair", "Show this exact same stone stair in exactly the same view, but a burning pine torch with an orange "
        "flame is now fixed in an iron ring on the curved wall in the upper right part of the picture. The torch lights the wall around it "
        "and the edges of the steps with warm orange light; the rest stays in dark blue-grey shadow." + NIGHT, 720, 1280),
]]

# Cảnh s3-1 (đêm cuối trong buồng tháp: Ragnald trao Chén cho Ermyn, Odric bỏ thuốc, có người đứng nấp sau tấm rèm). Hai đợt chạy song song.
# Ermyn, cậu bé nhìn sang phải; Ragnald, Odric nhìn sang trái. Chén là cái chén vàng có chân của s1-1; chén sừng vàng của Odric không chân.
GOB = " a small plain gold goblet with a stem and a round foot"
HORN = " a small plain yellow horn cup without a stem"
RUNS["s3-1-house"] = [[
    job("ragnald_give", "ragnald_cup", "Draw this same man in three-quarter view turned to the left, bending forward from the waist and "
        "holding out" + GOB + " with both his hands together, low in front of him to the left, as if giving it to a woman who sits lower "
        "down and is not in the picture. His face is grim and torn: brows knit, his mouth a little open as he speaks low, looking down to "
        "the left. His sword hangs in its scabbard at his belt. Only one goblet." + SAME_M),
    job("ragnald_torn", "ragnald_bag", "Draw this same man standing rigid in the same three-quarter view turned to the left, both his fists "
        "gripping the buckle of his sword-belt, his sword in its scabbard, no leather bag. His head is bent a little, his face pained and "
        "unwilling: brows drawn together and raised in the middle, tired eyes lowered, his mouth open as he speaks, looking down to the "
        "left." + SAME_M),
    job("ragnald_go", "ragnald", "Draw this same man walking away to the right, seen from behind in three-quarter back view, his long black "
        "cloak hanging from his shoulders down to his calves and hiding his arms, his head turned a little so that only the edge of his "
        "cheek and black beard is seen. No hands are visible." + SAME_M.replace(TWO, "")),
    job("odric_powder", "odric_offer", "Draw this same old man standing and stooping in three-quarter view turned to the left, his head bowed "
        "over his hands: in one hand he holds" + HORN + " in front of his breast, and with the other hand he holds a little black horn box "
        "upside down just above the cup and shakes grey powder from it into the cup. His face is calm and busy, his mouth closed, his "
        "eyes on the cup. The bunch of keys hangs at his girdle. Only one cup and one box." + SAME_M),
    job("odric_leave", "odric_lamp", "Draw this same old man walking away to the right in three-quarter view turned to the right, carrying "
        "his round horn lantern low in one hand, the thumb of his other hand resting on the little black horn box that hangs at his "
        "girdle beside the keys. No cup. His face is easy and content, a small closed-mouth smile, looking to the right." + SAME_M),
    job("hands_powder", "odric_offer", "Draw a large close-up of this old man's two wrinkled hands, filling the picture, both coming from "
        "grey wool sleeves: the hand at the left holds" + HORN + " upright, and the hand at the right holds a little black horn box "
        "tilted over it, shaking out a stream of grey powder that falls into the cup. Exactly two hands, each with five fingers. No head, no "
        "face, nothing else. Keep exactly the same drawing style, ink line work, hatching and colouring. Plain cream paper background, no "
        "text.", 768, 768),
    job("hands_powder_b", "odric_offer", "Draw a large close-up of this old man's two wrinkled hands, filling the picture, both coming from "
        "grey wool sleeves: the hand at the left holds" + HORN + " upright, and the hand at the right holds a little black horn box "
        "tilted over it, shaking out a stream of grey powder that falls into the cup. Exactly two hands, each with five fingers. No head, no "
        "face, nothing else. Keep exactly the same drawing style, ink line work, hatching and colouring. Plain cream paper background, no "
        "text.", 768, 768, seed=23),
    job("lantern", "odric_lamp", "Draw only this old man's round horn lantern by itself, standing upright on its flat base, large in the "
        "middle of the picture, with its warm yellow light and its ring on top. The man is gone, there is no hand and no other object. Keep "
        "exactly the same drawing style, ink line work and colouring. Plain cream paper background, no text.", 640, 768),
    job("hanging", "bg_bowerdoor", "Using exactly the drawing style of this picture, draw only one object on a plain cream paper background: a "
        "long heavy curtain of worn dark green wool hanging from a short iron rod at the top of the picture straight down to the bottom, "
        "falling in deep vertical folds with black shadows between them, closed, seen from the front, much taller than it is wide. No room, "
        "no wall, no floor, no door, no people, no text.", 640, 1152),
    job("bg_bowerdoor_shut", "bg_bowerdoor", "Show this exact same stone chamber in exactly the same view, but the heavy iron-bound oak door "
        "in the pointed stone archway is now shut: the closed door of dark oak planks with iron bands and an iron ring fills the whole "
        "archway, and the stair behind it cannot be seen. Keep every stone, the wall, the floor and the light exactly as they are." + NIGHT,
        720, 1280),
    job("bg_gallows", "bg_gate", "Draw a different view in the same castle in the same drawing style, as a tall upright picture: the paved "
        "castle yard at dusk seen from above, looking down from a high tower window. In the middle of the yard, close by the great gate in "
        "the grey stone wall, stands a new gallows of raw pale yellow timber: two upright posts, one cross-beam and one empty rope noose, "
        "with a few sawn planks and shavings on the ground beside it. Behind the wall are dark bare woods and a low grey-red dusk sky. Dim "
        "failing light." + NIGHT, 720, 1280),
]]
RUNS["s3-1-bed"] = [[
    job("ermyn_cup", "ermyn_stool", "Draw this same young woman sitting on the same stool in the same view turned to the right, holding"
        + GOB + " in her lap with both her hands. Her face is desperate and urgent: brows drawn together, wide bright eyes, her mouth open "
        "as she speaks, looking up to the right." + SAME_K),
    job("ermyn_doze", "ermyn_stool", "Draw this same young woman sitting slumped on the same stool in the same view turned to the right, "
        "holding" + GOB + " in her lap with both her hands, pretending to be asleep: her head sinks forward, her eyes are almost shut, only "
        "a thin slit of her eyes shows under her lashes, her mouth closed." + SAME_K),
    job("ermyn_fright", "ermyn_stool", "Draw this same young woman sitting very straight and stiff on the same stool in the same view turned "
        "to the right, holding" + GOB + " tightly in her lap with both her hands. Her face is frozen with fright: wide open eyes, raised "
        "brows, her mouth closed, looking to the right." + SAME_K),
    job("ermyn_hide", "ermyn_stool", "Draw this same young woman sitting on the same stool in the same view turned to the right, hiding" + HORN
        + " inside her grey cloak: one hand holds the cup close against her side, the other hand draws the edge of the cloak over it. Her "
        "face is composed and hard, her mouth closed, her eyes looking down to the right." + SAME_K),
    job("ermyn_verdict", "ermyn_touch", "Draw this same young woman sitting on the same stool in the same pose, one arm stretched out to the "
        "right with the palm held flat down, but her head is now raised: she looks straight to the right with a cold, certain face, wide "
        "steady eyes, her mouth open as she speaks low." + SAME_K),
    job("ermyn_window", "ermyn_tell", "Draw this same young woman standing barefoot at a window that is not in the picture, seen from the side "
        "in profile turned to the right, one hand lifted and laid flat on something in front of her at breast height, her other arm holding"
        + GOB + " against her breast. Her grey hood lies back on her shoulders. Her face has gone white and still: eyes fixed, lips pressed "
        "together, looking down to the right." + SAME_K),
    job("wulfric_weak", "wulfric_sleep", "Change only the boy: he is awake but too weak to lift his head from the pillow, his great dark eyes "
        "half open, faint shadows under his eyes, his lips a little parted, his face white and thin, looking up." + SAME_WB, 1056, 704),
    job("wulfric_sour", "wulfric_bed", "Change only the boy: he turns his face away with a bitter taste in his mouth, his nose wrinkled, his "
        "brows drawn together, his eyes narrowed, his mouth open as he speaks faintly; one hand pushes something away in front of him, "
        "the other lies on the fur." + SAME_WB, 1056, 704),
    job("fell_howl", "fell_sit", "Draw this same dog sitting on its haunches seen from the side turned to the right, its head thrown back and "
        "its muzzle pointing straight up at the sky, howling with its mouth open and its ears laid back." + SAME_F, 768, 896),
    job("fell_growl", "fell_lie", "Draw this same dog turned to the right, half risen: its hind legs still lying, its front legs pushed up "
        "straight, its head low and stretched forward, its lips drawn back from its teeth in a growl, its brows angry, its hair bristling "
        "on its neck, looking to the right." + SAME_F, 1024, 768),
    job("fell_head", "fell_lie", "Draw this same dog lying down in the same view turned to the right, its front paws stretched out in front of "
        "it, but with its head raised high and alert, ears lifted, mouth closed, looking to the right." + SAME_F, 1024, 768),
]]
RUNS["s3-1-wide"] = [[
    # hai tranh toàn cảnh cho đoạn mở đầu giới thiệu bối cảnh
    job("bg_greyhallow", "bg_gate", "Draw a different picture in the same drawing style, as a tall upright picture: the whole castle of "
        "Greyhallow seen from far off at dusk: one tall round grey stone tower with a few small glowing orange windows and a low walled "
        "yard with a gatehouse at its foot, standing on a bare dark hill; a narrow road winds up the hill to the gate, black bare woods "
        "stand at both sides, and there is a wide dusky red and grey-blue evening sky with long clouds above. No people." + NIGHT, 720, 1280),
    job("bg_dale", "bg_yard", "Draw a different picture in the same drawing style, as a tall upright picture: a wide green dale seen from "
        "high above on a clear spring evening: in the foreground a little clearing with one low stone house with a grass roof, an old elder "
        "tree and a small round stone well; behind it a dark wood; then a road and a thin river winding away through the hills; and far "
        "away at the top, small on a grey hill, one tall round stone tower. No people, no animals, no text, no letters.", 720, 1280),
]]

# Cảnh s3-2 (sáng thứ ba mươi, đại sảnh Greyhallow: vạch mặt Odric, Gerwin bị đâm, Wulfric uống Chén) và s3-3 (về giếng).
# Vẫn quy ước: Ermyn, Gerwin nhìn sang phải; Ragnald, Odric nhìn sang trái; cửa ra sân của đại sảnh ở đầu bên trái.
BOUND = (" His two wrists are tied together in front of his belly with a cord. He has no sword, no axe and no scabbard. A short stubbly "
         "yellow beard has grown on his cheeks and chin.")
SLING = " His right arm rests bent across his chest in a plain white linen sling tied round his neck."
FLOOR = " No furniture, no bed, no stool."
HALL = ("the great hall of an old castle at sunrise: a long high room of grey stone blocks with dark roof beams, a floor of stone flags "
        "strewn with rushes")
PALLET = (" There is no wooden bed: the boy lies on a low flat straw mattress covered with cream linen, lying directly on the ground, "
          "with the same white pillow and the same brown fur coverlet.")
SAME_BOY = (" Keep exactly the same boy: the same face and the same pale blond hair, and exactly the same drawing style, ink line work, "
            "hatching and colouring. He has exactly two arms and two hands.")
RUNS["s3-2-a"] = [[
    job("bg_hall", "bg_bowerdoor", "Using exactly the drawing style of this picture, draw a different place as a tall upright picture: " + HALL
        + ". At the left side a narrow pointed stone doorway stands open to a bright pale morning yard, and long yellow bars of sunlight "
        "fall from it across the floor to the right. In the middle of the back wall is a wide stone hearth with a low burning fire. Long "
        "empty wooden benches stand along the back wall. The lower third of the picture is empty open floor." + NIGHT, 720, 1280),
    job("bg_dais", "bg_bowerdoor", "Using exactly the drawing style of this picture, draw a different place as a tall upright picture: " + HALL
        + ". At the back is a low stone step, and on it stands a long heavy bare oak table seen from the front, its top at waist height, with "
        "nothing on it and one tall carved wooden chair behind it. On the wall above the table hangs a long black banner with a grey tower. "
        "Warm yellow morning light falls from the left. The lower third of the picture is empty open floor." + NIGHT, 720, 1280),
    job("gerwin_bound", "gerwin_talk", "Draw this same man walking slowly in three-quarter view turned to the right, his head up, his face "
        "hard and calm, his mouth closed, looking to the right." + BOUND + SAME_G),
    job("gerwin_block", "gerwin_talk", "Draw this same man standing with his feet planted wide apart in three-quarter view turned to the "
        "right, leaning a little forward to bar the way, his face stubborn and angry, looking to the right, his mouth closed. He holds his "
        "two tied fists up in front of his chest." + BOUND + SAME_G),
    job("gerwin_lunge", "gerwin_talk", "Draw this same man throwing his whole weight forward to the right in three-quarter view, one knee "
        "bent deep and the other leg stretched out behind him, his shoulder first, his two tied fists pushed out in front of him to the "
        "right, his teeth clenched, his face white with pain, looking to the right." + BOUND + SAME_G),
    job("gerwin_hurt", "gerwin_talk", "Draw this same man sitting on the ground in three-quarter view turned to the right, his knees bent, "
        "his back bent with pain, his face pale and drawn, his mouth closed, looking to the right. The cream cloth at his shoulder has a "
        "small dark red stain." + BOUND + SAME_G),
    job("gerwin_give", "gerwin_talk", "Draw this same man sitting on the ground in three-quarter view turned to the right, his knees bent. "
        "His shoulder is bound with clean white linen strips wound round it and across his chest, and that arm hangs straight down "
        "limp beside him with its hand on the ground; his other hand rests on his knee. His face is pale, tired and kind, his mouth a "
        "little open as he speaks, looking to the right. A short stubbly yellow beard on his chin. No cord, no sword, no axe." + SAME_G),
    job("odric_slack", "odric_murmur", "Draw this same old man standing in three-quarter view turned to the left, his arms hanging down, his "
        "hands open and empty, his mouth slightly open, his pale eyes wide, cold and empty, looking to the left. The black horn box is gone "
        "from his girdle, only the bunch of keys hangs there." + SAME_M),
    job("odric_seize", ["odric_murmur", "child"], "Draw the old man from Picture 1 and the boy from Picture 2 together. The old man stands in "
        "three-quarter view turned to the left, stepping to the left, his face in an angry snarl; with one arm he holds the boy close in "
        "front of him round the chest, and in his other hand, raised away to the left in front of them, he holds a short knife pointing to "
        "the left as a threat. The boy has pale blond hair, wears his cream linen shirt and is frightened." + PAIR),
    job("odric_strike", "odric_murmur", "Draw this same old man lunging forward to the left in three-quarter view turned to the left, one arm "
        "raised high with a short knife in its hand, the other arm held out in front of him, his teeth bared in a furious snarl, his white "
        "hair flying, looking to the left." + SAME_M),
    job("odric_pinned", ["odric_murmur", "soldier"], "Draw the old man from Picture 1 lying on his back on the ground, seen from the side, his "
        "head at the left and his feet at the right, his head and shoulders lifted a little, his face twisted with rage, his mouth open as "
        "he shouts, looking up to the left. Behind him kneels the man-at-arms from Picture 2, without any torch, who holds the old man down "
        "with both hands on his chest and arm." + PAIR, 1056, 704),
    job("odric_rage", "odric_murmur", "Draw a close picture of only the head and shoulders of this same old man in three-quarter view turned "
        "to the left, his white hair and beard ruffled, his face twisted with rage and scorn: brows drawn down, eyes hard, his mouth open as "
        "he shouts, looking to the left. No hands in the picture. Keep exactly the same person and exactly the same drawing style, ink line "
        "work, hatching and colouring. Plain cream paper background, no text.", 768, 768),
]]
RUNS["s3-2-b"] = [[
    job("wulfric_pallet", "wulfric_sleep", "Change only the bed: keep the same sleeping boy in the same pose." + PALLET + SAME_BOY
        + " Plain cream paper background, no text.", 1056, 704),
    job("wulfric_bread", "wulfric_bed", "Draw this same boy sitting straight up, awake and healthy, with rosy cheeks and a merry hungry smile, "
        "his mouth open as he calls out, both his hands held out in front of him to the right, the fur coverlet over his legs." + PALLET
        + SAME_BOY + " Plain cream paper background, no text.", 1056, 704),
    job("ermyn_kneel_cup", "ermyn_stool", "Draw this same young woman kneeling on the ground in the same view turned to the right, holding"
        + GOB + " in front of her breast with both her hands. Her face is pinched and tense, her mouth closed, looking down to the right."
        + FLOOR + SAME_K),
    job("ermyn_accuse", "ermyn_tell", "Draw this same young woman standing in three-quarter view turned to the right, one arm stretched out and "
        "pointing to the right with one finger, her other hand at her side, her head high, her face white and fierce, her mouth open as she "
        "speaks aloud, looking to the right." + SAME_K),
    job("ermyn_palm", "ermyn_touch", "Draw this same young woman kneeling on the ground in the same view turned to the right, one arm stretched "
        "out in front of her to the right with the palm held flat down, her other hand in her lap, her face grave and sad, her mouth closed, "
        "looking at her hand." + FLOOR + SAME_K),
    job("ermyn_give", "ermyn_stool", "Draw this same young woman kneeling on the ground in the same view turned to the right, leaning forward "
        "and holding out" + GOB + " to the right with both her hands at the height of her breast, a little tilted, as if giving a drink. Her "
        "face is calm and tender, her mouth closed, looking at the goblet." + FLOOR + SAME_K),
    job("ermyn_call", "ermyn_tell", "Draw this same young woman standing in three-quarter view turned to the right, holding" + GOB + " up in "
        "front of her face with both her hands, her eyes closed, her lips a little parted as she whispers. Her face is quiet." + SAME_K),
    job("ermyn_sink", "ermyn_stool", "Draw this same young woman sitting sunk down on the ground in the same view turned to the right, her legs "
        "folded to one side, leaning heavily on one hand on the ground, her other hand on her breast, her head hanging, her face grey, ill "
        "and exhausted but at peace, her eyes half closed, her mouth closed." + FLOOR + SAME_K),
    job("ragnald_box", "ragnald_order", "Draw this same man standing in three-quarter view turned to the left, one arm raised high above his "
        "head holding up a little black horn box with a short broken leather thong hanging from it, his other hand clenched at his side, "
        "his face cold and angry, his mouth open as he speaks, looking to the left." + SAME_M),
    job("ragnald_bind", "ragnald_cup", "Draw this same man kneeling on one knee in three-quarter view turned to the left, holding a strip of "
        "white linen between his two hands in front of him to the left. No goblet. His face is grave and ashamed, his mouth a little open as "
        "he speaks low, looking to the left." + SAME_M),
    job("ragnald_weep", "ragnald_cup", "Draw this same man kneeling on both knees on the ground in three-quarter view turned to the left, bent "
        "forward, hiding his face in both his hands. No goblet." + SAME_M),
    job("soldier_rest", "soldier", "Draw this same man-at-arms standing still in three-quarter view turned to the right, without any torch, both "
        "his hands resting on his belt, his mouth closed, his face watchful and uneasy, looking to the right." + SAME_M),
]]
GOWN = " He wears a little plain blue wool gown over his cream linen shirt, and small brown shoes; his cheeks are rosy and healthy."
NOCLOAK = " She has no cloak and no hood."
RUNS["s3-3-a"] = [[
    job("wulfric_fall", "child", "Draw this same boy with pale blond hair sitting on the ground where he has fallen, seen in three-quarter view "
        "turned to the right, leaning back on his two hands, his bare legs bent, his face frightened, looking up to the right." + SAME_BOY
        + PAPER, 896, 896),
    job("folk_old", "wife", "Change this woman into a different character and keep the picture otherwise the same: she is a stout old cook "
        "of sixty with a round wrinkled face, a white kerchief, a dark grey wool dress and a cream apron; she stands in three-quarter view "
        "turned to the right, one hand on her mouth in shock, looking to the right. Keep exactly the same drawing style, ink line work, "
        "hatching, colouring and plain cream paper background. Full body, no text."),
    job("folk_man", "gerwin", STYLE + "a young stable-lad of twenty with a plain broad face, brown hair cut round and no beard. He wears a "
        "simple dark brown wool tunic to his knees with a rope belt, grey hose and low leather shoes. No armour, no cloak and no weapon. He "
        "stands in three-quarter view turned to the right, his hands clasped in front of him, his face worried, looking to the right." + TWO
        + PAPER),
    job("ride_home", ["ragnald_ride", "gerwin_talk", "child"], "Draw the horse of Picture 1 as a light grey horse, walking slowly to the left, seen "
        "from the side. In the saddle sits the yellow-haired man from Picture 2 with his blue cloak, his right arm in a white linen sling, "
        "smiling a little, looking to the left; before him in the saddle sits the small boy from Picture 3, with pale blond hair and a blue "
        "wool gown, holding a red apple. The horse has exactly four legs." + PAIR, 960, 1056),
    job("gerwin_sling", "gerwin_talk", "Draw this same man standing in the same three-quarter view turned to the left, his other hand hanging "
        "free and empty at his side. No sword and no scabbard. His face is quiet and content, his mouth closed, looking to the left."
        + SLING + SAME_G),
    job("gerwin_glad", "gerwin_talk", "Draw this same man standing in three-quarter view turned to the right, his free left hand held out in "
        "front of him to the right, open. No sword and no scabbard. He smiles warmly, his mouth open as he speaks, looking to the right."
        + SLING + SAME_G),
    job("gerwin_pare", "gerwin_talk", "Draw this same man standing in three-quarter view turned to the left, his free left hand raised in front "
        "of him to the left at the height of his chest, holding a small knife. No sword. He laughs, his mouth open, his eyes merry, looking "
        "at the knife." + SLING + SAME_G),
    job("ashild", "wife", "Change this woman into a different character and keep the picture otherwise the same: she is a tall thin old woman of "
        "seventy with a kind wrinkled face and long grey hair in one plait, no kerchief, in a plain dark grey wool dress; she stands in "
        "three-quarter view turned to the left, both her arms held out in front of her to the left in welcome, her face moved and glad, "
        "looking to the left. Keep exactly the same drawing style, ink line work, hatching, colouring and plain cream paper background. Full "
        "body, no text."),
    job("ermyn_home", "ermyn", "Draw this same young woman walking barefoot in three-quarter view turned to the left, carrying" + GOB
        + " in front of her breast in both her hands. Her face is tired and glad, a soft closed smile, looking to the left." + NOCLOAK + SAME_K),
    job("ermyn_listen", "ermyn", "Draw this same young woman standing barefoot in three-quarter view turned to the right, holding" + GOB
        + " against her side in the crook of one arm, her other hand on her breast. Her face is deeply moved, her eyes wet, her mouth closed, "
        "looking to the right." + NOCLOAK + SAME_K),
    job("ermyn_pardon", "ermyn", "Draw this same young woman standing barefoot in three-quarter view turned to the right, holding" + GOB
        + " against her side in the crook of one arm, and reaching her other hand out and down to the right, open, as if to help up a man who "
        "kneels. Her face is gentle, her mouth a little open as she speaks, looking down to the right." + NOCLOAK + SAME_K),
    job("ermyn_niche", "ermyn", "Draw this same young woman standing barefoot, seen from the side in profile turned to the right, reaching up "
        "with both her arms and setting" + GOB + " on a high place that is not in the picture. Her face is quiet and glad, looking up at the "
        "goblet." + NOCLOAK + SAME_K),
]]
RUNS["s3-3-b"] = [[
    job("ashild_embrace", ["wife", "ermyn"], "Draw two women standing close together, seen from the side. At the left stands the young woman from "
        "Picture 2 with her long black braid and green dress, turned to the right, laughing and weeping at once, tears on her cheeks. At the "
        "right, facing her, stands a tall thin old woman of seventy with a kind wrinkled face and grey hair in a plait, in a plain dark grey "
        "wool dress, who holds the young woman's face between her two hands." + PAIR),
    job("wulfric_well", "child", "Draw this same boy with pale blond hair standing in three-quarter view turned to the right, one hand pointing "
        "to the right, his other hand holding a red apple, his face merry and curious, his mouth open as he speaks, looking up to the "
        "right." + GOWN + SAME_BOY + PAPER),
    job("ragnald_boy", ["ragnald_ride", "child"], "Draw the black-bearded man in black from Picture 1 riding slowly to the left on a light grey "
        "horse, seen from the side, one hand on the reins; before him in the saddle sits the small boy from Picture 2, with pale blond hair "
        "and a blue wool gown, who turns round to look back to the right and waves one hand. The horse has exactly four legs. The black cloak "
        "hangs down." + PAIR, 960, 1056),
    job("fell_drink", "fell_stand", "Draw this same dog seen from the side turned to the right, standing with its hind legs on the ground and its "
        "two front paws up on a low grey stone edge, its head bent down over the edge as it drinks." + SAME_F, 896, 896),
    job("ragnald_tell", "ragnald_talk", "Draw this same man standing in three-quarter view turned to the left, both his hands held open in front of "
        "him, palms up. His sword hangs in its scabbard at his belt. His face is humble and earnest, brows raised, his mouth open as he "
        "speaks, looking to the left." + SAME_M),
    job("ragnald_kneel", "ragnald_talk", "Draw this same man kneeling on one knee on the ground in three-quarter view turned to the left, his long "
        "black cloak spread behind him on the ground, one hand on his breast, the other on his raised knee, his head lifted, his face humble, "
        "his mouth open as he speaks, looking up to the left." + SAME_M),
    job("ragnald_bow", "ragnald_talk", "Draw this same man kneeling on one knee on the ground in three-quarter view turned to the left, his long "
        "black cloak spread behind him on the ground, both his hands resting on his raised knee, his head bowed low, his eyes cast down, his "
        "mouth closed." + SAME_M),
    job("ragnald_sword", "ragnald_talk", "Draw this same man standing in three-quarter view turned to the left, holding out in front of him to the "
        "left on both his open hands a long sword in a scabbard of worn red leather with a plain hilt, lying level. His face is open and "
        "moved, his mouth closed, looking to the left." + SAME_M),
    job("clasp", ["gerwin_talk", "ragnald_talk"], "Draw the two men standing face to face and clasping their left hands together between them at the "
        "height of their chests. At the left the yellow-haired man from Picture 1 with his blue cloak, turned to the right, his right arm "
        "in a white linen sling, smiling. At the right the black-bearded man from Picture 2 in his black cloak, turned to the left, with a "
        "small moved smile." + PAIR),
    job("home_pair", ["gerwin_talk", "ermyn"], "Draw the two people standing close side by side, both seen from behind, looking away from us. At the "
        "left the young woman from Picture 2 with her long black braid down her back and her green dress, barefoot, her head leaning a little "
        "toward him. At the right the yellow-haired man from Picture 1 in his long blue cloak, his arm round her shoulders." + PAIR),
    job("bg_grave", "bg_yard", "Draw a different picture in the same drawing style, as a tall upright picture: a small quiet grassy churchyard "
        "beside the wall of a little grey stone chapel on a clear spring morning. In the middle, near to us, stands one new upright gravestone "
        "of smooth pale grey stone with a rounded top, completely blank, with a few small white flowers in the grass at its foot. Green grass, "
        "soft light." + NIGHT, 720, 1280),
]]

# Vẽ lại các tấm hỏng của s3-2: hai cổ tay rời nhau, mất dây trói, mặt cậu bé thành tranh thiếu nhi
SRC["gerwin_block"] = "comic-v13/gerwin_block.jpg"
SRC["gerwin_hurt"] = "comic-v13/gerwin_hurt.jpg"
ROPE = (" His two wrists stay tied tightly together with the same brown rope, exactly as in the picture, both hands side by side. No armour plate on his "
        "shoulders, no sword.")
RUNS["s3-2-c"] = [[
    job("gerwin_bound", "gerwin_block", "Draw this same man walking slowly to the right in three-quarter view, his head up, his face hard and calm, his "
        "mouth closed, looking to the right. He holds his two tied hands low in front of his belly." + ROPE + SAME_G),
    job("gerwin_lunge", "gerwin_block", "Draw this same man throwing his whole weight forward to the right, his body leaning far to the right, one knee "
        "bent deep and the other leg stretched out behind him, pushing his two tied fists out in front of him to the right, his teeth clenched, "
        "looking to the right." + ROPE + SAME_G),
    job("wulfric_bread", "wulfric_bed", "Change only the pose of the boy and the bed. The boy now sits up straight, awake, with a small happy open-mouthed "
        "smile, looking to the right, one hand held out in front of him to the right with the palm up, the other hand on the fur coverlet. His eyes are "
        "small and natural with the same thin brows, exactly as in the picture; not a cartoon face." + PALLET + SAME_BOY
        + " Plain cream paper background, no text.", 1056, 704),
]]

# Vẽ lại Gerwin của s3-3: đợt đầu lấy mẫu gerwin_talk nên mất râu (s3-2 có râu ngắn), thừa một bàn tay và giáp vai; lấy mẫu gerwin_bound
SRC["gerwin_bound"] = "comic-v13/gerwin_bound.jpg"
FREE = (" There is no rope anywhere: his wrists are free. He keeps his short yellow beard and his blue cloak with the round gold clasp. No armour plate on "
        "his shoulders, no sword. His right arm is bent across his belly, and the forearm and the hand of that arm lie inside a plain white linen sling, a "
        "broad cloth that hangs from his neck; the hand of that arm is hidden in the cloth.")
RUNS["s3-3-c"] = [[
    job("gerwin_sling", "gerwin_bound", "Draw this same man standing still in three-quarter view turned to the right, both feet on the ground, his face quiet "
        "and content with a small closed smile, looking to the right. His other arm hangs down at his side, the hand open and empty." + FREE + SAME_G),
    job("gerwin_glad", "gerwin_bound", "Draw this same man standing still in three-quarter view turned to the right, both feet on the ground, smiling warmly, his "
        "mouth a little open as he speaks, looking to the right. His other arm is held out in front of him to the right, the hand open, palm up." + FREE + SAME_G),
    job("gerwin_pare", "gerwin_bound", "Draw this same man standing still in three-quarter view turned to the right, both feet on the ground, laughing, his mouth "
        "open, his eyes merry. His other arm is raised in front of him to the right at the height of his chest and that hand holds a small knife." + FREE + SAME_G),
], [
    job("clasp", ["gerwin_sling", "ragnald_talk"], "Draw the two men standing face to face, close to each other, shaking hands: one hand of each man, clasped "
        "together between them at the height of their chests. At the left the yellow-haired, yellow-bearded man from Picture 1 with his blue cloak, turned to "
        "the right, his other arm in the white linen sling, smiling. At the right the black-bearded man from Picture 2 in his black cloak, turned to the "
        "left, his other arm hanging at his side, with a small moved smile. Each man has exactly two arms." + PAIR),
    job("ride_home", ["ragnald_ride", "gerwin_sling", "child"], "Draw the horse of Picture 1 as a light grey horse, walking slowly to the left, seen "
        "from the side. In the saddle sits the yellow-haired, yellow-bearded man from Picture 2 with his blue cloak, one arm in the white linen sling, the "
        "other hand on the reins, smiling a little, looking to the left; before him in the saddle sits the small boy from Picture 3, with pale blond "
        "hair and a blue wool gown, holding a red apple. The horse has exactly four legs." + PAIR, 960, 1056),
]]
SRC["ref_embrace"], SRC["ref_sword"] = "comic-v13/ref_embrace.jpg", "comic-v13/ref_sword.jpg"      # ghép sẵn từ các hình cắt
# s3-3-b vẽ hỏng: Ermyn đội khăn đi giày, Ragnald chĩa gươm trần vào bạn. Vẽ lại từ hai ảnh ghép.
RUNS["s3-3-d"] = [[
    job("ashild_embrace", "ref_embrace", "Change only the arms of the old woman on the left: she lifts both her hands and gently holds the cheeks of the "
        "young woman on the right between her two palms. The two women stand close together and look into each other's eyes, both smiling with joy, both mouths "
        "closed. The young woman keeps holding the gold cup in front of her with both her hands. Keep their clothes, their hair, their bare feet and the "
        "plain cream background exactly as in the picture. Each woman has exactly two arms.", 960, 1152),
    job("ragnald_sword", "ref_sword", "Draw this same man holding out the red sheathed sword in front of him to the left as a gift, the sword lying level "
        "across his two open upturned hands. The whole sword stays inside its worn red leather scabbard, no bare blade. No brown bag at his belt, no other "
        "sword. His face is open and moved, his mouth closed, looking to the left." + SAME_M),
]]

# hai tấm hết bộ nhớ card ở khổ 960: vẽ lại ở khổ nhỏ hơn, mỗi tấm nhiều nhất hai ảnh mẫu
SRC["ref_riders"] = "comic-v13/ref_riders.jpg"
RUNS["s3-3-e"] = [[
    job("ashild_embrace", "ref_embrace", RUNS["s3-3-d"][0][0]["prompt"], 832, 1008),
    job("ride_home", ["ragnald_ride", "ref_riders"], "Draw the horse of Picture 1 as a light grey horse, walking slowly to the left, seen from the side, its "
        "whole body in the picture. The man of Picture 1 is not there. In the saddle sits the yellow-haired, yellow-bearded man from Picture 2 with his blue "
        "cloak hanging down behind him, one arm in the white linen sling, the other hand on the reins, smiling a little, looking to the left; before him in "
        "the saddle sits the small boy from Picture 2. The horse has exactly four legs." + PAIR, 896, 832),
]]

# tranh giải thích CineWeave: một toà xưởng cắt lớp, mỗi phòng một khâu (không thuộc phim nào)
XUONG = ("Using exactly the drawing style of this picture (realistic adventure comic, fine precise ink lines, hatching, naturalistic proportions, muted "
         "colours), draw a completely different place as a wide picture: one room of an old film studio around the year 1930, seen straight from the front "
         "like a stage set, level camera, the whole room in view, with a plain warm ochre plaster back wall, a wooden plank floor along the bottom edge and "
         "one lit lamp with a green metal shade hanging from the ceiling. The lamp is the only light: it falls from above. ")
XUONG_END = (" Nobody else is in the room. Every person has exactly two arms and two hands and naturalistic proportions, shown whole from head to feet. "
             "No letters, no writing, no signs, no frame.")
RUNS["xuong"] = [[
    job("x_world", "bg_room", XUONG + "In the middle stands a big table with a model landscape on it: green hills, a river, a small stone castle and "
        "tiny houses. A man of forty with a brown beard, rolled white shirt sleeves and a brown waistcoat leans over it and sets a small tower in place with "
        "one hand. Blank maps of coasts hang on the wall." + XUONG_END, 960, 768),
    job("x_vault", "bg_room", XUONG + "The back wall is filled from side to side with wooden card-catalogue drawers with brass handles. In the middle a "
        "grey-haired woman in a dark blue dress stands behind a tall reading desk, both hands resting on one huge open leather book." + XUONG_END, 960, 768),
    job("x_director", "bg_room", XUONG + "A stern woman of fifty with short black hair, in a dark red jacket, sits behind a heavy desk and presses a big "
        "wooden rubber stamp down on a sheet of paper with one hand. One neat pile of paper lies at her left, one at her right." + XUONG_END, 960, 768),
    job("x_writer", "bg_room", XUONG + "A thin young man with round glasses and a green cardigan sits at a long desk and writes with a pen, his head bent. "
        "Eight separate sheets of paper lie side by side in a row along the desk, and crumpled paper balls lie on the floor." + XUONG_END, 960, 768),
    job("x_editor", "bg_room", XUONG + "A woman of thirty with red hair tied up and a grey apron stands at a table and joins two long strips of paper end to "
        "end with both her hands. A pair of scissors and a pot of glue stand on the table." + XUONG_END, 960, 768),
    job("x_check", "bg_room", XUONG + "A bald man in a white work coat stands at a workbench and holds a big magnifying glass over a sheet of paper. On the "
        "bench stand a brass balance scale and a wooden ruler. Round brass gauges hang on the wall." + XUONG_END, 960, 768),
    job("x_readers", "bg_room", XUONG + "Two people sit apart in two armchairs, turned away from each other, each silently reading a stack of loose paper: "
        "on the left an old man with a white moustache, on the right a young woman with a black bob haircut and a yellow dress." + XUONG_END, 960, 768),
    job("x_board", "bg_room", XUONG + "A woman of thirty with a long brown braid and a blue smock stands at a tilted drawing board and draws with a pencil. "
        "The wall behind her is covered with many small pinned sketches of castles, horses and faces in neat rows." + XUONG_END, 960, 768),
    job("x_camera", "bg_room", XUONG + "An old film camera is fixed on a tall iron stand and looks straight down on a table with flat cut-out paper "
        "figures of a knight, a dog and a castle. A young man with dark skin and a grey flat cap moves the paper knight with one hand." + XUONG_END, 960, 768),
    job("x_sound", "bg_room", XUONG + "On the left a woman with curly hair and a purple dress stands reading from a sheet of paper before a big round old "
        "microphone on a stand. On the right a man with a grey beard sits and plays a cello." + XUONG_END, 960, 768),
    job("x_roof", "bg_gate", "Using exactly the drawing style of this picture, draw a completely different wide picture: only the roof of an old brick "
        "film studio of about 1930, seen straight from the front at the height of the roof, level camera: a broad low dark slate roof that reaches from the "
        "left edge to the right edge along the bottom, with a row of lit skylight windows, two brick chimneys with thin smoke and an old iron water tank, under "
        "a calm deep blue evening sky with a few clouds. No people, no letters, no writing, no signs.", 1216, 512),
]]


def encode(path, box=None):
    """Ảnh mẫu dạng JPEG base64. Model chỉ nhìn ảnh mẫu ở cỡ khoảng 704x704 điểm, nên ảnh lớn hơn được thu nhỏ bớt
    (Kaggle chỉ nhận mã nguồn dưới 1 MB). box = (x0, y0, x1, y1): chỉ gửi vùng đó, giữ nguyên cỡ (cho các bản vẽ lại một
    vùng nhỏ, job có "crop")."""
    im = Image.open(path).convert("RGB")
    k = (AREA / (im.width * im.height)) ** 0.5
    if box:
        im = im.crop(box)
    elif k < 1:
        im = im.resize((round(im.width * k / 16) * 16, round(im.height * k / 16) * 16), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=95 if box else 90)
    return base64.b64encode(buf.getvalue()).decode()


def main():
    name = sys.argv[1]
    rounds = json.loads(json.dumps(RUNS[name]))
    made, need = set(), []
    for rnd in rounds:
        for j in rnd:
            for n in j["images"]:
                if n not in made and n not in need:
                    assert n in SRC, f"{j['out']}: không có ảnh mẫu {n}"
                    need.append(n)
        made |= {j["out"] for j in rnd}
    # ảnh mẫu chỉ dùng để vẽ lại một vùng: chỉ gửi phần bao các vùng đó, toạ độ crop tính lại theo phần đã cắt
    jobs = [j for rnd in rounds for j in rnd]
    boxes = {}
    for n in need:
        using = [j for j in jobs if n in j["images"]]
        if using and all("crop" in j for j in using):
            w, h = Image.open(SRC_DIR / SRC[n]).size
            x0, y0 = min(j["crop"][0] for j in using), min(j["crop"][1] for j in using)
            x1, y1 = max(j["crop"][0] + j["crop"][2] for j in using), max(j["crop"][1] + j["crop"][2] for j in using)
            assert x0 >= 0 and y0 >= 0 and x1 <= w and y1 <= h, f"{n}: ô cắt ra ngoài ảnh {w}x{h}"
            boxes[n] = (x0, y0, x1, y1)
            for j in using:
                j["crop"] = [j["crop"][0] - x0, j["crop"][1] - y0, j["crop"][2]]
    inputs = {n: encode(SRC_DIR / SRC[n], boxes.get(n)) for n in need}
    cell = (HERE / "design" / "colab" / "cell.py").read_text()
    head = f"CFG = {json.dumps(CFG)}\nROUNDS = {json.dumps(rounds)}\nINPUTS = {json.dumps(inputs)}\n"
    (HERE / "design" / "colab" / "run.py").write_text(head + cell)
    print(name, [len(r) for r in rounds], "bản vẽ;", len(inputs), "ảnh mẫu;", round(len(head) / 1e6, 2), "MB")
    if "--kaggle" in sys.argv:
        lines = cell.split("\n")
        i = next(k for k, ln in enumerate(lines) if ln.startswith("OUT = "))
        lines[i] = 'OUT = "/kaggle/working/out"'
        head = head.replace(f"CFG = {json.dumps(CFG)}", f"CFG = {json.dumps({**CFG, 'dump': 1})}", 1)   # in tranh vào nhật ký
        Path(sys.argv[sys.argv.index("--kaggle") + 1]).write_text(head + "\n".join(lines))


if __name__ == "__main__":
    main()

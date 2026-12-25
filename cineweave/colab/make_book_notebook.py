"""Trial pictures for the picture book, on Colab.

  python3 colab/make_book_notebook.py make   -> colab/book_l4.ipynb
  python3 colab/make_book_notebook.py unpack <saved notebook> <folder>
How limbs are kept in order: a strong editing model; one person added at a time to an approved place; one gesture to a
picture, and hands that have nothing to do are out of sight; several drawings of each page, counted over by a second model.
How the look is kept: the good pictures of the first trial (runs/.../book/look) are the ground, and only the people are mended.
Models, all Apache 2.0 (read 2026-12-23): Qwen-Image-Edit-2511 with its Lightning 8-step LoRA, Qwen3-VL-8B-Instruct (counting). The movement cell is in git, commit cf3d0c7, for later.
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
END = "No text, no letters, no moon, no modern objects, no magic glow, human ears."
LOOK = ROOT / "runs/pipe-unpaid-loaf-2/book/look"
PAINT = "Keep the hand-painted gouache and watercolour look of image 1 exactly: the same soft brush, paper grain, outlines, colours and light."
MAUD = "a grown woman of twenty-five: adult face with a defined jaw and cheekbones, adult height and proportions with a smaller head, warm tired merry brown eyes, brown hair pinned up under a white linen kerchief tied behind, a plain medieval brown wool gown with a round neck and no collar, sleeves rolled above the elbow, floury bare forearms"
CORIN = "a grown young man of twenty-five: adult face, tall and slight, longish fair hair over the ears, grey eyes, grave and gentle, a plain medieval knee-length grey wool coat with horn buttons, long grey wool trousers tucked into worn leather boots, a woven willow pack-basket on his back"
SHEET = "A full-length character picture of one person alone on plain pale paper, standing, facing three-quarters."
ONE = ("Image 1 is a page of a picture book on which the figures have only been set in place roughly. Repaint it as one finished picture in the same soft hand-painted gouache and watercolour with fine dark outlines and muted night colours. "
       "Keep the place, and keep each person's position, size, face, hair and clothes. Let the light and the shadows of the place fall on the people. Change only what they do:")
KEEP = "Keep the place, the light, the painting style and both people with their faces, hair and clothes exactly."
DAWN = ONE.replace("muted night colours", "quiet grey colours of early morning before sunrise, smooth soft washes, no hard spots")
BOARD = [(440, 480), (640, 470), (1062, 518), (1125, 520), (1125, 704), (440, 704)]  # the baker stands behind this
BOTH = "Both are grown people of twenty-five. Exactly as on the page: the man's fair hair is long and falls below his jaw to his collar and no lower; the woman has an adult face with a defined jaw. Exactly two people."


def stall(place="D_stall"):
    return on(place, ("maud", 880, 880, 660, 0), ("corin", 345, 695, 640, 1), front=BOARD)


LOAF = "one small round brown loaf, smaller than his head"


def on(place, *people, crop=None, front=None):
    """A place with cut-out people in it: (name, middle x, foot y, height, turned round?)."""
    return {"on": place, "people": [list(p) for p in people], "crop": crop, "front": front}


# name: (people wanted, loaves wanted, width, height, how many, [(references, what to do)]); "@x" is this seed's own picture x
PAGES = {
    "p02": (1, 0, 1280, 704, 5, [([on("D_face", ("corin", 250, 1130, 1060, 1))], f"{ONE} the man stretches out one bare arm to the right and lays his hand flat on the larger handprint in the snow wall, so that his hand covers it and fits it exactly; we see the back of his hand. His other arm hangs down. He looks at his hand, startled. The very small handprint stays empty. Only one person.")]),
    "p04": (1, 0, 1280, 704, 4, [([on("D_face", ("sunnifa", 930, 1120, 1080, 0))], f"{ONE} the woman looks down at a long thin grey cord which she holds stretched before her between her two hands; there are small knots in the cord. The two handprints in the snow stay as they are. Human ears. Only one person.")]),
    "p10": (1, 1, 1280, 704, 5, [([on("D_face", ("corin", 860, 1130, 1060, 1))], f"{ONE} the man stands turned to the right, his eyes shut, and stretches one bare hand out to the right into the empty dark air of the gap at the right edge; under his other arm he holds {LOAF}. The two handprints in the snow at the left stay as they are. Only one person.")]),
    "p11": (2, 1, 1280, 704, 4, [([on("D_even", ("corin", 560, 690, 520, 1), ("sunnifa", 850, 695, 560, 0))], f"{DAWN} the fair-haired man at the left holds {LOAF}, in both hands before him and looks at the woman; the black-haired woman at the right looks at him, grave, her hands hidden under her cloak. Exactly two people, well apart.")]),
    "p11b": (2, 1, 1280, 704, 5, [([on("D_even", ("corin", 400, 1010, 880, 1), ("sunnifa", 900, 1030, 950, 0))], f"{DAWN} the black-haired woman at the right looks severe and lifts one open hand to forbid something. The fair-haired man at the left holds {LOAF}, in both hands and looks down at it, sad. Exactly two people, well apart.")]),
    "p12": (2, 1, 1280, 704, 4, [([on("D_even", ("sunnifa", 470, 700, 580, 1), ("corin", 830, 700, 550, 0))], f"{DAWN} the black-haired woman at the left has lent her cloak to the man: she stands in her plain long dark-blue gown without a cloak and holds a pair of grey gloves; the fair-haired man at the right wears her long grey cloak over his coat and holds {LOAF}, in both hands. They look at each other. Exactly two people, well apart.")]),
    "p06": (2, 1, 1280, 704, 4, [([stall()], f"{ONE} the woman behind the board laughs aloud with her eyes shut and leans with both hands on the board. The man stands with his arms hanging and looks at her, grave and puzzled. {LOAF[0].upper() + LOAF[1:]}, lies on the board beside the lantern, and a thin dusting of dry white flour lies on the board, dry as dust, with nothing wet and nothing dripping over the edge. {BOTH}")]),
    "p07": (2, 1, 1280, 704, 4, [([stall()], f"{ONE} the man holds {LOAF}, before his chest in his two hands and looks at the woman, his mouth a little open, astonished. The woman behind the board smiles at him, her two hands resting on the board, which is empty but for the lantern and some flour. {BOTH}")]),
    "p08": (1, 1, 1280, 704, 4, [([on("D_stallshut", ("corin", 345, 695, 640, 1))], f"{ONE} the man holds {LOAF}, against his chest in his two hands and looks at the closed wooden shutter of the stall, dismayed. The stall stays shut. His fair hair is long and falls below his jaw to his collar and no lower. Only one person.")]),
    "p13": (2, 0, 1280, 704, 4, [([stall("D_stallsign")], f"{ONE} the man reaches out one hand over the end of the board and lays down there a ring of thin silver leaves; his other arm hangs down. The woman behind the board looks at the silver ring, surprised, her hands resting on the board. The little painted sign with a loaf on it stays at the right. No bread on the board. {BOTH}")]),
    "p14": (5, 1, 1280, 704, 5, [([stall("D_stallfolk")], f"{ONE} on the board between them lie {LOAF}, and a ring of thin silver leaves. The woman behind the board is hurt, looks down at the loaf, her cheeks lightly flushed. The man stands with his arms hanging, unhappy. Far behind at the left three small grown village people laugh. {BOTH.replace('Exactly two people.', '')}")]),
    "p15": (2, 1, 1280, 704, 4, [([stall()], f"{ONE} the woman behind the board is hurt and angry, frowning, with natural skin and only a slight blush; she holds in both hands a small painted wooden sign with a picture of a loaf on it, without letters. The man holds {LOAF}, in his two hands, and a small ring of thin silver leaves lies on top of the loaf; he looks at her sadly. {BOTH}")]),
    "p16": (2, 1, 1280, 704, 4, [(["D_p17"], f"{KEEP} Change only this: nobody laughs. The plank door behind the man stands wide open on the snowy blue night; he stands in the doorway with snow on his hair, without logs, and holds {LOAF}, in both arms, looking at the woman. The woman, turned away from him, stern, lifts a tray of dough with both hands. In the fire of the oven a small painted wooden board is burning.")]),
    "p18": (2, 1, 1280, 704, 4, [(["D_p17"], f"{KEEP} Change only this: the man has put down the logs and stands close to the table. The woman holds out a small white cup of milk to him over the table with one hand, her face playfully grave; he reaches for it with one hand, smiling a little. {LOAF[0].upper() + LOAF[1:]}, lies alone on the table between them; the trays are gone.")]),
    "p19": (2, 0, 1280, 704, 4, [(["D_p17"], f"{KEEP} Change only this: nobody laughs. The man, without logs, stands close to the table and holds a small white cup in both hands, looking down into it. The woman stands still with one hand on a cloth on the table and looks past him, as if a thought had struck her. The trays are gone.")]),
    "p19b": (2, 0, 1280, 704, 4, [(["D_p17"], f"{KEEP} Change only this: nobody laughs. The man, without logs, stands at the open plank door with the snowy blue night behind him; he presses one hand flat over his own mouth, his eyes wide and unhappy, looking back at the woman. The woman leans over the table towards him, alarmed. A small white cup stands alone on the table; the trays are gone.")]),
    "p20": (2, 0, 1280, 704, 4, [([on("D_hedge", ("tibb", 470, 900, 800, 1), ("maud", 930, 920, 820, 0))], f"{ONE} the old man has taken off one mitten and holds a small white cup in his bare hand, looking down at it, all his slyness gone. The woman looks at his face, waiting, her arms hanging down. Exactly two people.")]),
    "p21": (2, 0, 1280, 704, 4, [([on("D_hedge", ("maud", 330, 1010, 900, 1), ("tibb", 850, 1000, 900, 0), crop=[330, 90, 950, 523])], f"{ONE} the old man at the right, sad and gentle, holds a small white cup against his chest with both hands and looks away over the field. The woman at the left looks at him, no longer smiling. Exactly two people, well apart.")]),
    "p22": (2, 0, 1280, 704, 4, [([on("D_hedge", ("maud", 800, 730, 560, 0), ("tibb", 1080, 740, 560, 0))], f"{ONE} the old man at the right stretches out one arm and points down the field to the far thin dark gap; his mouth is open, urging her. The woman at the left, startled, has turned to look where he points and gathers up her brown skirt with both hands to run. Exactly two people.")]),
    "p23": (2, 1, 1280, 704, 6, [([on("D_wall", ("corin", 655, 588, 190, 1), ("maud", 300, 770, 600, 1))], f"{ONE} the woman in front, seen from the side, runs to the right over the snow towards the gap, holding up her brown skirt with one hand and stretching out the other, calling. The man, small and far away in the gap, has turned round to her; he holds a small round brown loaf under one arm and stretches his other hand out to her. Footprints in the snow. Exactly two people, far apart.")]),
    "p24": (1, 0, 1280, 704, 5, [([on("D_faceshut", ("maud", 950, 1090, 1000, 0))], f"{ONE} the woman lays one palm flat upon the snow wall, not far from the two old handprints, and leans her forehead towards it, grieving, her eyes lowered; her other arm hangs down. The two handprints stay as they are. Only one person.")]),
}
NOW = "p02 p04 p06 p07 p08 p10 p11 p11b p12 p13 p14 p15".split()  # what this run draws: the rest of episodes 1 and 2; episode 3 waits for the next one
PAGES = {k: (*PAGES[k][:4], 3, PAGES[k][5]) for k in NOW}
# Second try, 2026-12-24. The pages above set people far too big for the place: by its doors a grown person with the feet at height y of D_stall is about 1.035 * (y - 333)
# points tall, so about 400 (a little more, for the big lantern) and not 640 at the stall; and everybody only stood there. Now the right size, a nearer camera, and people who do something.
def near(place, maud, corin, x0=200, y0=215, w=860):
    """The stall from nearer by, people in true size; maud and corin: (middle x, foot y) on the whole place."""
    k = 1280 / w; tall = lambda y: 1.2 * (y - 333) * k; at = lambda x, y: (round((x - x0) * k), round((y - y0) * k))
    return on(place, ("maud", *at(*maud), round(tall(maud[1]) * .95), 0), ("corin", *at(*corin), round(tall(corin[1])), 1), crop=(x0, y0, w, round(w * 704 / 1280)), front=[at(*p) for p in BOARD])


ALIVE = ("Image 1 is a page of a picture book on which the figures are only stiff paper cut-outs that mark where each person stands and how tall they are. Redraw the page as one finished ink and watercolour picture, muted night colours, lantern light. "
         "Keep the place, and each person's place, true size, face, hair and clothes, but draw them as living people in natural, easy poses with weight, bent joints and folds that follow the body, looking at each other. What happens:")
FREE = ("Paint a new page of a picture book in ink and watercolour, muted night colours, lantern light. The place is the market stall of image 1, seen from nearer by at the height of the eyes. The man is the man of image 2, the woman is the woman of image 3: "
        "the same faces, hair and clothes. True proportions: both are grown people of ordinary height, the board of the stall reaches to their waists, the roof of the stall is well above their heads, and the houses behind are far off and taller than people. Natural, easy poses. What happens:")
LAUGH = f"the woman behind the board laughs so hard that she bends forward and holds on to the edge of the board. The man stands close before the board, leans a little towards her and looks at her floury forearms, earnest and puzzled. {LOAF[0].upper() + LOAF[1:]}, lies on the board. {BOTH}"
GIVE = f"the woman leans over the board and lays {LOAF}, into the man's two open hands, and smiles at him. He stands close before the board, his hands held out under the loaf, and looks from the loaf up to her, startled. There is only this one loaf. {BOTH}"
TRIAL = {f"{p}{v}": (2, 1, 1280, 704, 2, [(refs, f"{how} {what}")]) for p, what in (("p06", LAUGH), ("p07", GIVE))
         for v, refs, how in (("a", [near("D_stall", (760, 640), (400, 685))], ALIVE), ("b", ["D_stall", "C_corin_1", "C_maud_3"], FREE))}
# The way that was approved on page 7 (2026-12-24): no collage; the model sets the scene itself from the place and the approved character pictures.
RULES = ("True proportions: all are grown people of ordinary height, and houses, doors and the stall keep their true size beside them. Natural, easy poses, as caught in the middle of a movement. "
         "The fair-haired man keeps the face of his picture; his hair falls to his collar and no lower; his willow pack-basket stays high on his back on its two shoulder straps.")
AT_STALL = ("Paint a new page of a picture book in ink and watercolour, muted night colours, lantern light. The place is the market stall of image 1, seen from nearer by at the height of the eyes. "
            "The man is the man of image 2, the woman is the woman of image 3: the same faces, hair and clothes. The board of the stall reaches to their waists and its roof is well above their heads. "
            "The woman stands inside the stall behind the board. The man stands outside in the snow in front of the board, never inside the stall. Exactly two people. " + RULES + " What happens:")
AT_WALL = ("Paint a new page of a picture book in ink and watercolour. The place is image 1: a high wall of old snow with two handprints pressed into it, a large one and below it a very small one, and at the right the dark gap. "
           "Keep the wall, both handprints and the gap as they are, the handprints no bigger than they are. The person is the person of image 2, with the same face, hair and clothes, and stands close before the wall, so near that we see the person only from the hips up, "
           "and a hand of this person is just as large as the large handprint. Only one person. " + RULES + " What happens:")
AT_GAP = ("Paint a new page of a picture book in ink and watercolour, in the quiet grey colours of early morning before sunrise. The place is image 1: the gap in the wall of snow, and through it the wide grey land with the little stone hut and the bare tree far away. "
          "Keep the hut and the tree far off and small. The man is the man of image 2 and the woman is the black-haired woman of image 3: the same faces, hair and clothes. They stand near to us in the gap, facing each other, seen from the knees up, "
          "and they are much taller in the picture than the far hut. Exactly two people, a step apart. " + RULES + " What happens:")
ONE_LOAF = "There is only this one loaf in the whole picture."
NEW = {k: (people, loaves, 1280, 704, 3, [(refs, f"{head} {what}")]) for k, people, loaves, refs, head, what in (
    ("p02", 1, 0, ["D_face", "C_corin_1"], AT_WALL, "the man, at the left, turned to the wall, has pulled off one grey glove and lays his bare right hand flat into the large handprint; his palm and fingers lie right on top of the large handprint and hide it, so that no large handprint is seen any more, only his hand in its place. He holds the glove in his other hand and stares at his hand, startled. The very small handprint below stays empty. There is exactly one man in the picture and he is seen once only."),
    ("p04", 1, 0, ["D_face", "C_sunnifa_2"], AT_WALL.replace(RULES.split("as caught in the middle of a movement. ")[1], "There is no man in the picture."), "the black-haired woman, at the right of the handprints, holds a long thin grey cord with small knots in it stretched between her two hands and looks down at one knot between her fingers, thoughtful. She does not touch the wall. There are exactly two hands in the whole picture, both hers, both on the cord; no other hand, arm or person anywhere."),
    ("p06", 2, 1, ["D_stall", "C_corin_1", "C_maud_3"], AT_STALL, f"the woman laughs so hard that she bends forward and holds on to the edge of the board with both floury hands, her eyes shut. The man stands right at the board, as near to us as she is and as large, with both his hands laid on the edge of the board, and bends a little towards her, earnest and puzzled, not laughing. {LOAF[0].upper() + LOAF[1:]}, lies on the board by the lantern. {ONE_LOAF}"),
    ("p07", 2, 1, ["D_stall", "C_corin_1", "C_maud_3"], AT_STALL, f"the woman leans over the board and lays {LOAF}, into the man's two open hands, and smiles at him. He holds his hands out under the loaf and looks up from it to her, startled. {ONE_LOAF} The lantern stands on the board, plain to see."),
    ("p08", 1, 1, ["D_stallshut", "C_corin_1"], AT_STALL.replace("the woman is the woman of image 3: the same faces", "with the same face").replace("The woman stands inside the stall behind the board. ", "").replace("Exactly two people.", "Only one person; the stall is shut with its wooden shutter down, and nobody else is there."),
     f"the man has laid one open hand against the closed shutter, as one who has just knocked and got no answer; with his other arm he holds {LOAF}, against his chest. His head is bowed, dismayed. {ONE_LOAF}"),
    ("p10", 1, 1, ["D_face", "C_corin_1"], AT_WALL.replace("ink and watercolour.", "ink and watercolour, in the grey light before sunrise."), f"the man stands in front of the white snow wall in the middle of the picture, his whole body before the white wall and not in the dark, turned to the right, his eyes shut. His bare right arm reaches out to the right, past the edge of the wall, and his open hand is in the dark of the gap, touching nothing. Under his other arm he holds {LOAF}. {ONE_LOAF} Both handprints stay empty at the left."),
    ("p11", 2, 1, ["D_even", "C_corin_1", "C_sunnifa_2"], AT_GAP, f"the man, at the left, holds {LOAF}, before him in both hands, as a thing he does not know what to do with, and looks at the woman, asking. The woman, at the right, grave, holds up before him a thin grey cord with one knot in it. {ONE_LOAF}"),
    ("p11b", 2, 1, ["D_even", "C_corin_1", "C_sunnifa_2"], AT_GAP, f"the woman, at the right, severe, lifts one open hand to forbid something. The man, at the left, holds {LOAF}, in both hands and looks down at it, sad. {ONE_LOAF}"),
    ("p12", 2, 1, ["D_even", "C_corin_1", "C_sunnifa_2"], AT_GAP, f"the woman has lent the man her cloak: she stands at the left in her plain long dark-blue gown, without a cloak, and holds a pair of grey gloves in one hand; the man, at the right, wears her long grey cloak over his coat and holds {LOAF}, in the crook of his arm. They look at each other, and she almost smiles. Exactly two people: one black-haired woman and one fair-haired man, each seen once; the only cloak in the picture is on the fair-haired man's shoulders. {ONE_LOAF}"),
    ("p13", 2, 0, ["D_stallsign", "C_corin_1", "C_maud_3"], AT_STALL, "the man, a little out of breath from hurrying, lays a collar of thin silver leaves on the board under the lantern with one hand. The woman has her arms crossed and looks down at the silver, one eyebrow lifted. The little painted sign with a loaf on it hangs at the right as in image 1. No bread anywhere."),
    ("p14", 5, 1, ["D_stallfolk", "C_corin_1", "C_maud_3"], AT_STALL.replace("Exactly two people.", "These two are near to us; the village people of image 1 stay far behind, small, and laugh."), f"the man, his coat unbuttoned, has just laid {LOAF}, whole and uneaten, on the board beside a collar of thin silver leaves, and his hand is still on the loaf. The woman looks down at the loaf, hurt, her cheeks lightly flushed. {ONE_LOAF}"),
    ("p15", 2, 1, ["D_stall", "C_corin_1", "C_maud_3"], AT_STALL, f"the woman, angry and hurt, her brows drawn together and her mouth pressed shut and turned down, not smiling at all, with only a slight blush, pushes {LOAF}, back into the man's arms with both hands across the board; a collar of thin silver leaves lies on top of the loaf. He takes it against his chest and looks at her sadly. A small painted wooden sign with a picture of a loaf, without letters, lies on the board. {ONE_LOAF}"),
)}

# Part 3 (pages 16 to 24), the same way: the bakehouse, the thorn hedge, the Wall.
RULES_IN = RULES.replace("his willow pack-basket stays high on his back on its two shoulder straps", "he carries no basket: his willow pack-basket stands on the floor beside the door")
RULES_FOLK = RULES.split("The fair-haired man")[0]
RULES_CHILD = RULES_FOLK.replace("all are grown people of ordinary height", "a grown person is of ordinary height, and the little girl reaches only to a grown person's waist")
AT_BAKE = ("Paint a new page of a picture book in ink and watercolour, muted colours, warm firelight. The place is the bakehouse of image 1: the stone oven with its fire at the right, the long wooden table in the middle, the plank door and the small window in the wall at the left. "
           "Keep the oven, the table, the door and the window where they are. The man is the man of image 2, the woman is the woman of image 3: the same faces, hair and clothes. They stand on the floor of the bakehouse by the table, near to us, seen from the knees up; "
           "the table reaches to their hips and the top of the oven is above their heads. Exactly two people. {} What happens:")
AT_HEDGE = ("Paint a new page of a picture book in ink and watercolour, muted night colours, snow light. The place is image 1: the snowy field at night with the thorn hedge at the top of the field. Keep the hedge and the field as they are. "
            "The old man is the old man of image 2, in his white fur coat and brown felt hat, with his white moustache; the woman is the woman of image 3: the same faces, hair and clothes. They stand in the snow by the hedge, near to us, seen from the knees up, a step apart; "
            "the hedge reaches to their waists. Exactly two people. " + RULES_FOLK + "What happens:")
NEW.update({k: (people, loaves, 1280, 704, 3, [(refs, f"{head} {what}")]) for k, people, loaves, refs, head, what in (
    ("p16", 2, 1, ["D_bake", "C_corin_1", "C_maud_3"], AT_BAKE.format(RULES), f"the plank door at the left stands wide open on the snowy blue night. The man stands in the doorway with snow on his fair hair and holds {LOAF}, in both arms, looking at the woman. The woman, at the table, turned away from him, stern, lifts a tray of dough with both hands and does not look at him. In the fire of the oven a small painted wooden board is burning. {ONE_LOAF}"),
    ("p17", 2, 0, ["D_bake", "C_corin_1", "C_maud_3"], AT_BAKE.format(RULES_IN), "the man carries an armful of split logs across the room towards the oven, his lips pursed as one who whistles, his eyes laughing. The woman, at the table with her floury hands on a tray of dough, has turned her head to him and laughs aloud. The door is shut."),
    ("p18", 2, 1, ["D_bake", "C_corin_1", "C_maud_3"], AT_BAKE.format(RULES_IN), f"the woman holds out a small white cup of milk to the man over the corner of the table with one hand, her face playfully grave. He takes the cup with one hand, as grave as she. {LOAF[0].upper() + LOAF[1:]}, lies alone on the table between them. {ONE_LOAF} No trays on the table. The door is shut."),
    ("p19", 2, 0, ["D_bake", "C_corin_1", "C_maud_3"], AT_BAKE.format(RULES_IN), "the man holds a small empty white cup in both hands and looks down into it. The woman stands still with one hand on a cloth on the table and looks past him, as if a thought had just struck her. Nobody laughs. The table is bare but for her cloth. The door is shut."),
    ("p19b", 2, 1, ["D_bake", "C_corin_1", "C_maud_3"], AT_BAKE.format(RULES), f"the plank door at the left stands wide open on the snowy blue night. The man stands in the doorway, turned back to look at the woman; he presses one hand flat over his own mouth, his eyes wide and unhappy, and holds {LOAF}, under his other arm. The woman leans over the table towards him, alarmed. A small white cup stands alone on the table. {ONE_LOAF}"),
    ("p20", 2, 0, ["D_hedge", "C_tibb_2", "C_maud_3"], AT_HEDGE, "the old man, at the left, has taken off one mitten and holds a small white cup in his bare hand, feeling its rim with his thumb and looking down at it, all his slyness gone. The woman, at the right, looks at his face, waiting, her arms hanging down."),
    ("p21", 2, 0, ["D_hedge", "C_tibb_2", "C_maud_3"], AT_HEDGE, "the old man, at the right, sad and gentle, holds a small white cup against his chest with both hands and looks away down the field. The woman, at the left, looks at him, no longer smiling."),
    ("p22", 2, 0, ["D_hedge", "C_tibb_2", "C_maud_3"], AT_HEDGE, "the old man, at the right, stretches out one arm and points far down the field; his mouth is open, urging her. The woman, at the left, startled, has turned her head to look where he points and gathers up her brown skirt with both hands to run."),
    ("p23", 2, 1, ["D_wall", "C_corin_1", "C_maud_3"],
     "Paint a new page of a picture book in ink and watercolour, muted night colours. The place is image 1: the high wall of old snow under the night sky, far off across the snowy field, with its dark gap in the middle. Keep the wall and the gap far away, as they are. "
     "The woman is the woman of image 3 and the man is the man of image 2: the same faces, hair and clothes. Exactly two people, far apart. " + RULES + " What happens:",
     f"the woman is near to us at the left, large, seen from the side: she runs to the right over the new snow towards the gap, holding up her brown skirt with one hand and stretching out the other, calling. The man is very small and far away: he stands in the gap of the wall, no taller than a third of the wall, turned round to her, and stretches one hand out to her; under his other arm he holds {LOAF}. Her footprints lie in the snow behind her. {ONE_LOAF}"),
    ("p24", 1, 0, ["D_faceshut", "C_maud_3"],
     "Paint a new page of a picture book in ink and watercolour, muted night colours. The place is image 1: a wall of old snow with two old handprints pressed into it, a large one and below it a very small one; there is no gap in it any more. Keep the wall and both handprints as they are, no bigger than they are. "
     "The woman is the woman of image 2, with the same face, hair and clothes; she stands close before the wall, so near that we see her only from the hips up. Only one person; no man anywhere. " + RULES_FOLK + "What happens:",
     "the woman, at the right of the two old handprints, lays one palm flat upon the snow of the wall beside them, not on them, and bows her head towards the wall, grieving, her eyes lowered; her other arm hangs down. The two old handprints stay empty. Exactly two hands in the picture, both hers."),
)})

# Part 4 (pages 25 to 31b): the third Longest Night; the field before the Wall, the cold bakehouse, and what old Tibb remembers.
POT = "a small round black iron pot with a lid and a wire handle, a thin line of red light glowing round the edge of its lid"
AT_FIELD = ("Paint a new page of a picture book in ink and watercolour, muted night colours, the deep blue of a clear, bitter cold dusk. The place is image 1: the snowy field before the high wall of old snow with its dark gap. "
            "Keep the wall and its gap far away behind, and small. The man is the man of image 2 and the woman is the woman of image 3: the same faces, hair and clothes. They are near to us in the field, facing each other, a step apart, "
            "and they are much taller in the picture than the far wall. Exactly two people. " + RULES + " What happens:")
COLD = (AT_BAKE.replace("muted colours, warm firelight", "muted night colours, the dim blue light of a winter night, and a little red glow from the iron pot").replace("the stone oven with its fire at the right", "the stone oven at the right")
        .replace("Keep the oven, the table, the door and the window where they are.", "Keep the oven, the table, the door and the window where they are; but the oven is cold and dark, with no fire and no light in it at all, and a long black crack runs up its stone dome. There are no trays and no bread."))
OLD_YOUNG = ("The man is the man of image 2, the woman is the woman of image 3", "The old man is the old man of image 2, in his white fur coat and brown felt hat, with his white moustache; the young man is the fair-haired man of image 3")
LONG_AGO = ("Paint a new page of a picture book in ink and watercolour, in pale, faded blue and grey, as a thing remembered from long ago. The place is image 1: the high wall of old snow at night, with no gap in it anywhere. "
            "The child is the little girl of image 2, six years old, in her grey hooded cloak: the same face and clothes. She is small beside the wall, which is many times her height. " + RULES_CHILD + "What happens:")
NEW.update({k: (people, loaves, 1280, 704, 3, [(refs, f"{head} {what}")]) for k, people, loaves, refs, head, what in (
    ("p25", 2, 1, ["D_wall", "C_corin_1", "C_maud_3"],
     "Paint a new page of a picture book in ink and watercolour, muted night colours, the deep blue of a clear, bitter cold dusk. The place is image 1: the high wall of old snow across the snowy field, with its dark gap in the middle. Keep the wall and the gap as they are. "
     "The woman is the woman of image 3 and the man is the man of image 2: the same faces, hair and clothes. Exactly two people. " + RULES + " What happens:",
     f"the woman stands near to us at the left, large, seen from behind and a little from the side, a shawl round her shoulders, waiting, quite still. The man, smaller and farther off, walks towards her out of the dark gap over the snow: he holds {LOAF}, under his left arm, and from his right hand hangs {POT}; the red light falls on the snow at his feet. {ONE_LOAF}"),
    ("p26", 2, 1, ["D_wall", "C_corin_1", "C_maud_3"], AT_FIELD, f"the woman, at the left, holds out one open hand to the man, asking, earnest. The man, at the right, holds {LOAF}, under his left arm, and with the finger and thumb of his right hand he holds the top button of his own grey coat, as one about to pull it off; he looks at her, torn. {POT[0].upper() + POT[1:]}, stands on the snow between them. {ONE_LOAF}"),
    ("p26b", 2, 1, ["D_wall", "C_corin_1", "C_maud_3"], AT_FIELD, f"the man, at the right, holds {LOAF}, before him in both hands and looks down at it, tenderly; every button is still on his grey coat. The woman, at the left, watches his face, anxious, her hands pressed together. {POT[0].upper() + POT[1:]}, stands on the snow between them. {ONE_LOAF}"),
    ("p27", 2, 0, ["D_wall", "C_corin_1", "C_maud_3"], AT_FIELD.replace("facing each other, a step apart", "kneeling in the snow, facing each other"),
     "both kneel in the snow with a small round black iron pot standing open on the snow between them; in the pot lies one single red coal, glowing, and its red light shines up on their faces and hands. The woman holds her two bare hands open over the coal to warm them and looks down at it, wondering. The man holds the lid of the pot in one hand and looks at her hands, gentle. No bread in the picture."),
    ("p28", 2, 0, ["D_bake", "C_corin_1", "C_maud_3"], COLD.format(RULES), f"the woman stands right in front of the cold oven, with her back to it and both her arms stretched out wide to either side to bar the way, facing the man, fierce and frightened for him. The man, at the left, faces her and holds {POT}, by its handle in one hand; he is calm."),
    ("p28b", 2, 0, ["D_bake", "C_tibb_2", "C_corin_1"], COLD.replace(*OLD_YOUNG).format(RULES), f"the old man, at the right, grave, not jesting, has taken off one mitten and holds up his bare open hand before the young man as he speaks. The young man, at the left, holds {POT}, by its handle and looks steadily at the old man's face."),
    ("p29", 1, 0, ["D_shut", "D_child"], LONG_AGO, "the little girl stands alone close before the wall, seen from the side from head to foot, and lays one small bare hand flat upon the snow of the wall, looking up at it, lost. Only one person; nobody else anywhere."),
    ("p29b", 2, 0, ["D_shut", "D_child"], LONG_AGO, "a young man with a dark moustache, in a long grey hooded cloak, kneels in the snow before the little girl, so that his head is no higher than hers, and puts a small white cup into her two hands; his face is kind and sad. The little girl holds the cup with both hands and looks at it; there are tears on her cheeks. Exactly two people: the kneeling man and the child."),
    ("p30", 2, 0, ["D_bake", "C_corin_1", "C_maud_3"], COLD.format(RULES), "the man stands at the dark mouth of the cold oven and tips a small round black iron pot with both hands, so that one single red coal falls from the pot into the oven; the coal glows bright red and throws red light on his hands and face and on the stones of the oven mouth. The woman stands beside the oven, her arms fallen to her sides, her sleeves rolled up, and watches the coal, wondering."),
    ("p31", 6, 3, ["D_street"],
     "Paint a new page of a picture book in ink and watercolour, muted night colours. The place is image 1: the snowy lane between the stone houses of the village at night. Keep the houses and the lane as they are. " + RULES_FOLK + "What happens:",
     "in the wall of the nearest house one small window glows deep red, round and low, and throws red light over the snow; the door beside it stands open with warm red light inside. Small figures of village people, men, women and children in brown and green wool, hurry over the snow towards that door from down the lane, far from us and seen from behind; two of them come away from the door with round steaming loaves in their hands. Nobody is near to us; no large faces."),
    ("p31b", 2, 3, ["D_bake", "C_corin_1", "C_maud_3"], AT_BAKE.format(RULES).replace("warm firelight", "warm red light from the oven"), "the woman, with a long iron rake in both hands, draws one single glowing red coal out of the mouth of the oven. The man stoops beside her and holds a small round black iron pot open under the mouth of the oven with both hands to catch the coal. In the oven there is no wood, only a deep red glow. A row of round brown loaves lies on the table."),
)})

# Part 5 (pages 32 to 42): the reckoning at the Wall, the cloak, a year after, and the child who gets home.
RULES_BARE = RULES.replace("his willow pack-basket stays high on his back on its two shoulder straps", "he carries no basket")
GREY = ("muted night colours, snow light. The place is image 1: the snowy field at night", "the quiet grey colours of early morning before sunrise. The place is image 1: the snowy field")
HALF = "half of a small round brown loaf, torn across"
AT_STALL_HIS = ("Paint a new page of a picture book in ink and watercolour, muted night colours, lantern light. The place is the market stall of image 1, seen from nearer by at the height of the eyes. The board of the stall reaches to the waist of a grown person and its roof is well above their heads. "
                "{} Exactly two people. " + "{}" + "What happens:")
BAKER = "The man is the man of image 2, with the same face, hair and grey coat; he is the baker now: he stands inside the stall behind the board, without any basket, his sleeves rolled up and flour on his forearms, and the top button of his grey coat is missing."
NEW.update({k: (people, loaves, 1280, 704, 3, [(refs, f"{head} {what}")]) for k, people, loaves, refs, head, what in (
    ("p32", 3, 0, ["D_wall", "C_corin_1", "C_maud_3"], AT_FIELD.replace("Exactly two people.", "These two are near to us; and far behind them, small, in the dark gap of the wall, stands one black-haired woman in a long grey cloak, quite still. Three people in all."),
     f"the woman, at the left, holds out {POT}, to the man with both hands, offering it. The man, at the right, has put both his hands behind his back and will not take it; he looks at the pot, unhappy. No bread in the picture."),
    ("p32b", 2, 2, ["D_wall", "C_corin_1", "C_maud_3"], AT_FIELD, f"the man, at the right, his coat unbuttoned, has just broken a small round brown loaf in two: he holds out one half to the woman with one hand and holds the other half in his other hand, near his mouth; he looks at her, at peace. The woman, at the left, takes her half with both hands, her eyes wide. A small round black iron pot stands on the snow beside them. There are exactly two halves of bread in the picture and no other bread."),
    ("p33", 2, 0, ["D_face", "C_maud_3", "C_sunnifa_2"],
     "Paint a new page of a picture book in ink and watercolour, in the quiet grey colours of early morning before sunrise. The place is image 1: a high wall of old snow with two old handprints pressed into it, a large one and below it a very small one, and at the right the dark gap. "
     "Keep the wall, both handprints and the gap as they are, the handprints no bigger than they are. The brown-haired woman is the woman of image 2 and the black-haired woman in the long grey cloak is the woman of image 3: the same faces, hair and clothes. "
     "They stand close before the wall, seen from the hips up, one on either side of the handprints. Exactly two people, both women; no man. " + RULES_FOLK + "What happens:",
     "the brown-haired woman, at the left, points with one finger at the very small handprint low in the snow and looks at the other woman. The black-haired woman, at the right, looks down at the very small handprint, stricken, one hand lifted to her own breast. Nobody touches the wall; both handprints stay empty."),
    ("p34", 2, 0, ["D_even", "C_corin_1", "C_sunnifa_2"], AT_GAP.replace(RULES, RULES_BARE), "the woman, in her plain long dark-blue gown, has just laid her own long grey cloak round the man's shoulders and holds its two edges together at his chest with both hands, looking up into his face, gentle for the first time. The man, wrapped in the cloak, looks at her, astonished. The first pale light of morning comes down the snow wall behind her. The only cloak in the picture is on the man."),
    ("p35", 2, 0, ["D_even", "C_corin_1", "C_sunnifa_2"], AT_GAP.replace(RULES, RULES_BARE), "the man, wearing the long grey cloak over his coat, holds the woman's hand in both of his and presses her fingers shut over a small round horn button, urgent, speaking to her. The woman, in her plain long dark-blue gown without a cloak, looks down at their hands, moved. Low golden light of sunrise lies just above the ground behind them."),
    ("p36", 2, 0, ["D_hedge", "C_corin_1", "C_maud_3"], AT_HEDGE.replace(*GREY).replace("The old man is the old man of image 2, in his white fur coat and brown felt hat, with his white moustache", "The man is the man of image 2").replace(RULES_FOLK, RULES_BARE + " "),
     "the man, with a long grey cloak over his coat, holds a small round black iron pot open before him in both hands; in it lies one red coal with a little grey ash on it. The woman breaks a small dry twig from the thorn hedge with one hand and lays it on the coal with the other; she smiles. He laughs, though his cheeks are wet with tears."),
    ("p37", 2, 1, ["D_stall", "C_corin_1", "C_sunnifa_2"], AT_STALL_HIS.format(BAKER + " The woman is the black-haired woman of image 3, in her long grey cloak, with the same face and hair, very severe; she stands outside in the snow in front of the board.", RULES_FOLK),
     "the man and the woman hold one round steaming loaf between them over the board, his two hands on it and her two hands on it, and neither lets go; they look at each other, and both almost smile. A small round horn button lies on the board under the lantern. There is only this one loaf in the whole picture."),
    ("p38", 2, 1, ["D_stall", "C_maud_3", "D_child"], AT_STALL_HIS.format("The woman is the woman of image 2, with the same face, hair and clothes; she stands inside the stall behind the board. The child is the little girl of image 3, six years old, in her grey hooded cloak, with the same face; she stands alone outside in the snow in front of the board, and she is so small that only her head and shoulders are above the board.", RULES_CHILD),
     "the woman leans far over the board and puts one small round sweet bun into the two lifted hands of the little girl. The little girl holds up both hands for it and looks up at the woman, grave. One woman and one child; nobody holds the child's hand."),
    ("p39", 2, 1, ["D_stall", "C_maud_3", "D_child"], AT_STALL_HIS.format("The woman is the woman of image 2, with the same face, hair and clothes; she stands inside the stall behind the board. The child is the little girl of image 3, six years old, in her grey hooded cloak, with the same face; she stands alone outside in the snow in front of the board, and she is so small that only her head and shoulders are above the board.", RULES_CHILD),
     "the little girl holds a small round sweet bun in both hands and laughs aloud, looking up at the woman. The woman leans on the board on both elbows, her face down near the child's, her lips pursed as one who whistles, her eyes laughing. One woman and one child."),
    ("p40", 1, 0, ["D_face", "D_child"],
     "Paint a new page of a picture book in ink and watercolour, in the quiet grey colours of early morning before sunrise. The place is image 1: a high wall of old snow with two old handprints pressed into it, a large one and below it a very small one, and at the right the dark gap. "
     "Keep the wall, the large handprint and the gap as they are. The child is the little girl of image 2, six years old, in her grey hooded cloak: the same face and clothes. She stands close before the wall, seen from the side from the knees up, and the very small handprint is at the height of her shoulder. Only one person. " + RULES_CHILD + "What happens:",
     "the little girl lays her own small bare hand right into the very small handprint, and it fits exactly, so that her hand hides the very small handprint; she looks at her hand in wonder. In her other hand she holds half a small sweet bun. The large handprint above stays empty."),
    ("p41", 2, 0, ["D_hedge", "C_tibb_2", "C_maud_3"], AT_HEDGE.replace(*GREY), "the old man, at the left, pulls his mitten back on over his bare hand, and his old face is glad and tired, with a small smile. The woman, at the right, smiles at him and lays one hand on his arm."),
    ("p42", 0, 0, ["D_hedge"], "Paint a new page of a picture book in ink and watercolour, in the first golden light of a winter sunrise. The place is image 1: the snowy field with the thorn hedge at the top of it. Keep the hedge and the field as they are. What happens:",
     "nobody is there: no people anywhere. The thorn hedge stands alone in the first light of the morning, with a little gold on its top twigs and long blue shadows on the snow. Three lines of footprints lead away from the hedge, up and out of the picture. The sky is clear and pale."),
)})

# Pages 30 and 31b drawn again from nearer by (book-7 kept the whole room and let the two stand about idle): the place is the oven alone.
AT_OVEN = ("Paint a new page of a picture book in ink and watercolour, muted night colours. The place is image 1: the great stone oven of the bakehouse seen from near by, with its arched mouth, the stack of logs beside it and the end of the wooden table at the lower left. "
           "Keep the oven where it is and as large as it is. {} The man is the man of image 2, the woman is the woman of image 3: the same faces, hair and clothes. They stand close before the oven, near to us, seen from the knees up, "
           "and their heads are about as high as the top of the arch of the oven mouth. Exactly two people. " + RULES + " No trays and no bread anywhere. What happens:")
NEW.update({k: (people, loaves, 1280, 704, 3, [(refs, f"{head} {what}")]) for k, people, loaves, refs, head, what in (
    ("p30", 2, 0, ["D_oven", "C_corin_1", "C_maud_3"], AT_OVEN.format("But the oven is cold and dark, with no fire, no flames and no logs inside it, and a long black crack runs up its stone dome; the room is dim and blue."),
     "the man stands at the left of the oven mouth and tips a small round black iron pot with both hands towards the dark mouth of the oven, so that one single red coal falls from the pot into the oven; the coal glows bright red and throws red light on his hands and face and on the stones of the oven mouth. The woman stands at the right of the oven mouth, her sleeves rolled up, her hands empty, and watches the coal, wondering."),
    ("p31b", 2, 0, ["D_oven", "C_corin_1", "C_maud_3"], AT_OVEN.format("Inside the oven there are no logs and no flames, only a deep red glow, which lights the room warm and red."),
     "the woman stands at the right of the oven mouth and holds a long iron rake in both hands, with which she draws one single glowing red coal out of the mouth of the oven to its stone edge. The man stands at the left of the oven mouth and holds a small round black iron pot open in both hands just under the edge, to catch the coal; he looks at the coal."),
)})


# Mending: a drawn picture that is nearly right is image 1, and only the one wrong thing is changed (drawing anew kept making the same mistake).
MEND = ("Image 1 is a finished page of a picture book. Keep the whole picture exactly as it is: the place, the light, the painting style, and every person with face, hair, clothes, position and size. Change only this:")
EDIT = {k: (people, loaves, 1280, 704, 3, [([base], f"{MEND} {what}")]) for k, people, loaves, base, what in (
    ("p02e", 1, 0, "E_p02", "remove the left one of the two large handprints, so that the snow there is smooth and empty, and remove the basket at the bottom right corner. The man's hand stays flat on the one large handprint that is left. The very small handprint stays. Exactly one man."),
    ("p04e", 1, 0, "E_p04", "remove the hand and wrist that come up from the bottom edge of the picture; there is only snow there. The end of the grey cord hangs down loose from the woman's own hand. Exactly two hands in the picture, both hers."),
    ("p06e", 2, 1, "E_p07", f"the woman now laughs aloud with her eyes shut, bent forward, and holds on to the edge of the board with both hands. The man's hands are empty and rest on the edge of the board; he looks at her, earnest and puzzled, not laughing. {LOAF[0].upper() + LOAF[1:]}, lies on the board beside the lantern. {ONE_LOAF}"),
    ("p02f", 1, 0, "E_p02b", "move the man's open hand a little to the left, so that his palm and fingers lie flat on top of the grey handprint and cover most of it. Nothing else changes. Exactly one man, exactly one large handprint."),
    ("p06f", 2, 0, "E_p07", "only the woman's face and head: she laughs aloud, her mouth wide open, her eyes shut, her head tipped back a little. The man, his hands, the loaf, the lantern, the stall and everything else stay exactly as they are. Exactly two people: the woman inside the stall, the fair-haired man outside."),
    ("p10e", 1, 1, "E_p10", "remove the small hand that sticks out of the dark at the right edge behind the basket; the dark there is empty. The man keeps his two arms as they are: one hand on the wall, the other holding the loaf."),
    ("p12e", 2, 1, "E_p12", f"the fair-haired man now wears a long grey cloak over his shoulders, on top of his coat, and holds {LOAF}, in the crook of his arm. The black-haired woman, in her dark-blue gown without a cloak, holds a pair of grey gloves in one hand. {ONE_LOAF} Exactly two people."),
)}
# Part 3, mended from the nearest of three (book-6): pages 17, 21, 22 and 24 passed as drawn.
EDIT.update({k: (people, loaves, 1280, 704, 2, [([base], f"{MEND} {what}")]) for k, people, loaves, base, what in (
    ("p16e", 2, 1, "E_p16", "the fair-haired man holds no tray: he holds one small round brown loaf against his chest with both arms."),
    ("p16g", 2, 1, "E_p16", "the fair-haired man holds no tray: he holds one small round brown loaf against his chest with both arms. And the woman has turned her head away from him, towards the oven; she does not smile, she is stern."),
    ("p18e", 2, 1, "E_p18", "there are no trays of dough on the table any more: instead one small round brown loaf lies alone on the table between the two people. The small white cup in the woman's hand stays."),
    ("p18g", 2, 1, "E_p18", "there are no trays of dough on the table any more: instead one small round brown loaf lies alone on the table between the two people. The small white cup in the woman's hand stays. And the man carries no basket on his back: his willow pack-basket stands on the floor beside the door."),
    ("p19e", 2, 0, "E_p19", "the man carries no basket on his back: his willow pack-basket stands on the floor beside the door."),
    ("p19be", 2, 0, "E_p19b", "the man presses his open right hand flat over his own mouth, so that his mouth is hidden behind his hand; his eyes are wide and unhappy."),
    ("p20e", 2, 0, "E_p20", "the old man does not drink: he holds the small white cup lower, in front of his chest, in his bare right hand, which has no mitten on it, and he looks down at the cup, grave. His left hand keeps its grey mitten."),
    ("p23e", 2, 1, "E_p23", "the fair-haired man stands inside the dark gap of the wall, in the middle of its opening, small, facing the woman, with one hand held out to her; nobody stands at the right of the gap any more."),
)})
# Part 4, mended from the nearest of three (book-7): pages 25, 26b, 28, 29b and 31 passed as drawn. And page 20 once more: the mitten.
EDIT.update({k: (people, loaves, 1280, 704, 2, [([base], f"{MEND} {what}")]) for k, people, loaves, base, what in (
    ("p20f", 2, 0, "E_p20b", "the old man's right hand, the hand that holds the small white cup, is bare: there is no mitten on it, and we see his bare fingers round the cup. His other hand keeps its grey mitten."),
    ("p26e", 2, 1, "E_p26", "the fair-haired man holds the loaf in the crook of his left arm only; with the finger and thumb of his right hand he holds the top button of his own grey coat, at his throat, as one about to pull it off."),
    ("p27e", 2, 0, "E_p27", "in the black iron pot on the snow there are no flames and no smoke: one single red coal lies in the pot, with a small red glow."),
    ("p28be", 2, 0, "E_p28b", "the old man has turned towards the young man and holds up his bare right hand, open, without a mitten, between them, as he speaks gravely; the young man has turned his head and looks at the old man."),
    ("p29e", 2, 0, "E_p29", "the standing man wears a long grey hooded cloak that reaches to his ankles, the same grey as the child's, instead of his jacket and trousers, and he has a dark moustache; he has turned his head and looks down at the little girl."),
    ("p29g", 1, 0, "E_p29", "the standing man is gone: there is no man in the picture, only the little girl alone before the wall of snow, with her small hand laid flat upon the snow of the wall."),
    # part 1, to match the lines put back into the reading: Tibb pays in cheeses; the loaf is still on the board while she laughs at "white dust"
    ("p05e", 2, 0, "E_p05", "on the snow at the old man's feet, in front of him, stands a row of five round pale yellow cheeses, each as big as a loaf of bread."),
    ("p06e", 2, 1, "E_p06", "the fair-haired man's hands are empty and hang at his sides; the round brown loaf lies on the wooden board beside the lantern."),
    ("p06g", 2, 1, "E_p06", "the fair-haired man's hands are empty and hang at his sides; the round brown loaf lies on the wooden board beside the lantern. The woman's bare forearms are white with flour up to the elbows."),
)})

# part 5: three mends, and two pages made out of a page that passed (the same people in the same place at a new deed)
EDIT.update({k: (people, loaves, 1280, 704, 2, [([base], f"{lead} {what}")]) for k, people, loaves, base, lead, what in (
    ("p34e", 2, 0, "E_p34", MEND, "the black-haired woman wears no cloak and no hood: she wears only her plain long dark-blue gown with long sleeves. The only cloak in the picture is the grey cloak round the man's shoulders."),
    ("p37e", 2, 1, "E_p37", MEND, "the black-haired woman has turned towards the man and holds the other side of the round loaf with both her hands, so that the two of them hold the one loaf between them over the board, and they look at each other."),
    ("p40e", 1, 0, "E_p40", MEND, "the very small handprint low down at the left is gone: the snow is smooth and white there. The child's grey cloak is plain grey cloth, with no marks and no spots on it."),
    ("p32k", 3, 2, "E_p32", KEEP + " Change only this:", "the small black iron pot now stands on the snow between them, with no glow. The man's coat is unbuttoned; he has just broken a small round brown loaf in two: he holds out one half to the woman with one hand and holds the other half in his other hand, near his mouth, and looks at her, at peace. The woman takes her half with both hands, her eyes wide. There are exactly two halves of bread in the picture."),
    ("p35k", 2, 0, "E_p34", KEEP + " Change only this:", "the black-haired woman wears no cloak and no hood, only her plain long dark-blue gown with long sleeves. The man, still wrapped in the long grey cloak, holds her right hand in both of his hands and presses her fingers shut over something small, speaking to her, urgent; she looks down at their hands, moved. Low golden light of sunrise lies just above the ground behind them."),
)})

# book-12: the two oven pages stood and looked at us (the best of three redraws is the ground now), page 28b once more with heads only, and one half of bread too many on 32b
EDIT.update({k: (people, loaves, 1280, 704, 2, [([base], f"{lead} {what}")]) for k, people, loaves, base, lead, what in (
    ("p30k", 2, 0, "E_p30", KEEP + " Change only this:", "the man has turned to the oven, so that we see him from the side: with both hands he tips the small round black iron pot over the mouth of the oven, and one single glowing red coal falls out of the pot into the oven. The woman has turned her head to the oven and watches the coal, her hands empty at her sides. Nobody looks at us."),
    ("p30m", 2, 0, "E_p30", MEND, "the man and the woman have both turned their heads towards the mouth of the oven and look at the small black pot there, not at us; one single glowing red coal lies in the mouth of the oven beside the pot."),
    ("p31k", 2, 0, "E_p31b", KEEP + " Change only this:", "the man holds a small round black iron pot open in both hands at the stone edge of the oven mouth, and the one glowing red coal now lies inside the pot; the woman holds the long handle of an iron rake in both hands, its iron end resting on the edge of the pot. Both look down at the coal in the pot. Nobody looks at us."),
    ("p31m", 2, 0, "E_p31b", MEND, "the man holds a small round black iron pot in both hands close to the stone edge of the oven mouth, and the one glowing red coal lies inside the pot, no longer on the stone; the man and the woman both look down at the coal in the pot, not at us."),
    ("p28bf", 2, 0, "E_p28b", MEND, "the old man has turned his head towards the young man beside him and looks at him gravely, his mouth open as he speaks; the young man has turned his head towards the old man and looks at him."),
    ("p32m", 3, 2, "E_p32b", MEND, "the man's outstretched right hand is empty and open, palm up: there is no bread in it. There are exactly two pieces of bread in the picture: the half in the woman's hands and the half in the man's left hand."),
)})

# book-13, page 28b a third way (the owner asked for one more try): the old man's face changed whenever his head was turned (moustache lost, a beard grown),
# so one mend turns only the young man's head, and two give the old man's own picture as image 2 to hold his face
FACE = ("Image 2 shows the old man of image 1 alone, for his face only: a big white moustache, a clean-shaven chin with no beard, white hair under a brown hat. He keeps exactly that face. "
        "There are exactly two people in the picture.")
EDIT.update({k: (2, 0, 1280, 704, 2, [(refs, f"{lead} {what}")]) for k, refs, lead, what in (
    ("p28bg", ["E_p28b"], MEND, "the young man has turned his head towards the old man beside him and looks at the old man's face, listening. The old man is not changed at all: his face, his big white moustache, his hat and his pose stay exactly as they are."),
    ("p28bh", ["E_p28b", "C_tibb_2"], MEND, "the old man has turned his head a little towards the young man beside him and looks at him gravely, his mouth a little open as he speaks; the young man has turned his head and looks at the old man. " + FACE),
    ("p28bk", ["E_p28b", "C_tibb_2"], KEEP + " Change only this:", "the two men have turned to face each other: the old man, at the left, has pulled off his right mitten and holds up his bare open right hand between them as he speaks gravely; the young man looks steadily at the old man's face. Nobody looks at us. " + FACE),
)})

# book-14, part 4 checked line by line against the tale (the owner found it full of faults). In the pictures themselves: stacks of firewood in the bakehouse
# on the very night the village has none; on page 28 the woman smiles at us instead of barring the oven, and neither dough nor children are there; nobody
# drew the small girl of page 30 or the eating of page 31, where people carry loaves INTO the bakehouse; on 31b the woman poses with a garden rake;
# on page 25 the young man stands outside from the first line; on page 26 his hair is twice as long as on the pages around it.
ONE = "Image 1 is a finished page of a picture book. Keep the place, the light and the painting style exactly."
EDIT.update({k: (people, loaves, 1280, 704, 2, [(refs, f"{lead} {what}")]) for k, people, loaves, refs, lead, what in (
    ("p25e", 1, 0, ["F_p25"], MEND, "the young man by the dark gap is gone, with his basket, his loaf and his hanging pot: where he stood there is only the wall of snow and the snowy ground, "
     "and there is no red glow on the snow. The dark gap in the wall stays open and empty. The woman in the foreground is not changed. There is exactly one person in the picture."),
    ("p25g", 4, 0, ["F_p25", "D_folk"], MEND, "the young man by the dark gap is gone, with his basket, his loaf and his hanging pot, and there is no red glow on the snow. Instead, in the mouth of the dark gap "
     "stand three far-off people in long grey hooded cloaks, like the three of image 2, side by side, looking out; each is as small as the young man was. The woman in the foreground is not changed."),
    ("p26h", 2, 0, ["F_p26"], MEND, "the young man's blond hair is shorter: it ends at his collar and does not fall over his shoulders or his chest. Nothing else about him changes."),
    ("p28m", 2, 0, ["F_p28"], MEND, "all the firewood is gone: there are no logs by the door at the left and no logs in the arch under the oven, only bare stone floor and an empty dark arch. "
     "The woman is not smiling: her face is stern, her mouth shut, and she looks at the young man, not at us. On the table lie six round lumps of pale raw bread dough on a floured board."),
    ("p28k", 5, 0, ["F_p28"], KEEP + " Change only this:", "the woman now stands directly in front of the mouth of the oven, at the right, with her back to the oven and both arms stretched out wide to bar it; "
     "her face is stern, not smiling, and she looks at the young man. The young man, at the left, holds the black iron pot by its wire handle in his right hand, down at his side; there is no pot on the table. "
     "On the table lie six round lumps of pale raw bread dough on a floured board. All the firewood is gone: no logs by the door and none under the oven. "
     "Three small children in brown clothes sit on the floor along the wall under the window, watching. Nobody looks at us."),
    ("p28bl", 2, 0, ["F_p28b", "C_tibb_2"], MEND, "the stack of logs behind the table is gone: where it stood there is only the bare blue stone wall and the stone floor. There is no firewood anywhere in the picture. " + FACE),
    ("p30l", 2, 0, ["F_p30"], MEND, "all the firewood is gone: the stack of logs behind the young man is gone, with bare stone wall in its place, and the arch under the oven is empty and dark, with no logs in it. "
     "The young man's long coat is plain grey wool, not blue."),
    ("p30g", 3, 0, ["F_p28"], KEEP + " Change only this:", "the young man holds the black iron pot by its wire handle low in front of him in his right hand; there is no pot on the table. "
     "A small girl of five in a brown dress, with brown hair in two short plaits, stands close in front of him, her head no higher than his belt, and holds the round belly of the pot between both her small hands "
     "to warm them, looking at the pot. The woman has let both her arms fall to her sides; she is not smiling; she looks down at the little girl's hands. "
     "All the firewood is gone: no logs by the door and none under the oven. Nobody looks at us."),
    ("p31l", 6, 0, ["F_p31"], MEND, "the three people far off in the lane have turned round and walk towards us, towards the house with the round red window at the left, their faces lit red. "
     "The people at the open red door at the right carry nothing: there are no loaves and no steam in their hands; they are only going in at the door."),
    ("p31t", 2, 1, ["F_p28b", "C_maud_3"], ONE, "Keep the old man at the left exactly, with his face, his big white moustache, his clean-shaven chin, his brown hat and his white fur coat. Change only this: "
     "the young man is gone; in his place, at the right, stands the woman of image 2, in her brown dress and white kerchief, turned to the old man. She holds out one round brown loaf of bread in both hands, "
     "and the old man takes it in his two grey-mittened hands. Both look at the loaf. The stack of logs is gone: behind the table is bare stone wall. The mouth of the oven behind them glows red with heat. "
     "There are exactly two people in the picture. Nobody looks at us."),
    ("p31c", 2, 1, ["F_p28b"], ONE, "Keep the young man at the right exactly, with his face, his blond hair to the collar and his grey coat. Change only this: the old man is gone; in his place, at the left "
     "and lower down, stands a small boy of seven with short brown hair and a brown coat, his head no higher than the young man's chest. "
     "The boy holds a torn piece of warm bread in both hands and looks up at the young man's face. The young man looks down at the boy; his own hands are empty. "
     "The stack of logs is gone: behind the table is bare stone wall. The mouth of the oven behind them glows red with heat. There are exactly two people in the picture. Nobody looks at us."),
    ("p31bl", 2, 0, ["F_p31b"], MEND, "the woman has turned her head to the young man beside her and looks at his face, serious, not smiling; she no longer looks at us. Instead of the big rake she holds a short iron fire shovel, "
     "pointing down. All the firewood is gone: where the stack of logs stood there is bare stone wall and floor, and the arch under the oven is empty."),
)})

ASK = ("Look at this picture-book illustration very carefully, limb by limb. Answer with one JSON object and nothing else: "
       '{"people": number of people, "hands": [number of visible hands of each person], "legs": [number of visible legs of each person], '
       '"stray_limb": true if any arm, hand or leg belongs to nobody or grows from a wrong place, "merged": true if two bodies run into each other, '
       '"child": true if any person looks like a child, "loaves": number of loaves, "loaf_too_big": true if a loaf is bigger than a head, "short_hair": true if there is a fair-haired man whose hair does not reach below his jaw}')

CELLS = [
    ("md", "# Sách tranh: mười hai trang còn thiếu của tập 1 và 2\n\nChọn GPU **L4** (Runtime > Change runtime type), bấm **Run all**, chờ chữ **DONE**, rồi **File > Save a copy in GitHub**, nhánh `claude/dunsany-dataset`, một lần thôi. Không cần khóa hay token nào. Khoảng một tiếng đến một tiếng rưỡi."),
    ("code", "# 1. Libraries and the job\n!pip install -q diffusers==0.43.0 'bitsandbytes>=0.48' peft accelerate\nimport json, os, gc, time, io, math, re, base64, torch\nfrom PIL import Image\nJOB = json.loads(r'''__JOB__''')\nos.makedirs('out', exist_ok=True)\nassert torch.cuda.is_available(), 'Chua chon GPU: Runtime > Change runtime type'\nT0 = time.time()\nGB = torch.cuda.get_device_properties(0).total_memory / 1e9\nprint(torch.cuda.get_device_name(0), round(GB), 'GB')\nassert GB > 20, 'Can GPU L4: Runtime > Change runtime type'"),
    ("code", """# 2. The good pictures of the first trial, the ground for these
exec(JOB['tools'])
ref = {n: Image.open(io.BytesIO(base64.b64decode(b))) for n, b in JOB['look'].items()}
cuts = {n[2:]: im.convert('RGBA') for n, im in ref.items() if n[:2] == 'P_'}
ref = {n: im.convert('RGB') for n, im in ref.items()}
print(list(ref))"""),
    ("code", """# 3. The strong editing model, made small enough for the card
from diffusers import BitsAndBytesConfig as DQ, FlowMatchEulerDiscreteScheduler, PipelineQuantizationConfig, QwenImageEditPlusPipeline
from transformers import BitsAndBytesConfig as TQ
q = PipelineQuantizationConfig(quant_mapping={'transformer': DQ(load_in_8bit=True) if GB > 35 else DQ(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.bfloat16), 'text_encoder': TQ(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.bfloat16)})
sch = FlowMatchEulerDiscreteScheduler.from_config({'base_image_seq_len': 256, 'base_shift': math.log(3), 'max_image_seq_len': 8192, 'max_shift': math.log(3), 'num_train_timesteps': 1000, 'shift': 1.0, 'shift_terminal': None, 'time_shift_type': 'exponential', 'use_dynamic_shifting': True})
big = QwenImageEditPlusPipeline.from_pretrained(JOB['qwen'], scheduler=sch, quantization_config=q, torch_dtype=torch.bfloat16)
big.load_lora_weights(JOB['fast'], weight_name=JOB['fast_file'])
big.to('cuda'); big.set_progress_bar_config(disable=True)
def draw(prompt, refs, seed, w, h):
    return big(image=refs, prompt=prompt, true_cfg_scale=1.0, num_inference_steps=8, width=w, height=h, generator=torch.Generator('cuda').manual_seed(seed)).images[0]
def pic(n, seed):
    if isinstance(n, dict):
        im = pic(n['on'], seed)
        if n['crop']: x, y, cw, ch = n['crop']; im = im.crop((x, y, x + cw, y + ch)).resize((1280, 704), 3)
        return compose(im, n['people'], cuts, front=n['front'])
    return grade(Image.open(f'out/{n[1:]}_{seed}.png'), ref['K_' + n[1:]], .7) if n[0] == '@' else ref[n]
print('ready', round(time.time() - T0), 's')"""),
    ("code", """# 4. The pages, one person added at a time
for pg, (people, loaves, w, h, n_, steps) in JOB['pages'].items():
    for seed in range(1, n_ + 1):
        t = time.time(); prev = None
        for refs, todo in steps:
            prev = draw(f"{todo} {JOB['end']}", [pic(n, seed) for n in refs], seed, w, h)
        prev.save(f'out/{pg}_{seed}.png'); print(pg, seed, round(time.time() - t), 's')
big = None; gc.collect(); torch.cuda.empty_cache()"""),
    ("code", """# 5. A second model counts people, hands and legs; the best come first
S = {}
try:
    from transformers import AutoModelForImageTextToText, AutoProcessor
    pr = AutoProcessor.from_pretrained(JOB['eye']); eye = AutoModelForImageTextToText.from_pretrained(JOB['eye'], dtype=torch.bfloat16).to('cuda')
    for pg, (people, loaves, w, h, n_, _) in JOB['pages'].items():
        for seed in range(1, n_ + 1):
            n = f'{pg}_{seed}'
            try:
                m = [{'role': 'user', 'content': [{'type': 'image', 'image': Image.open(f'out/{n}.png')}, {'type': 'text', 'text': JOB['ask']}]}]
                x = pr.apply_chat_template(m, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors='pt').to('cuda')
                a = pr.batch_decode(eye.generate(**x, max_new_tokens=200, do_sample=False)[:, x['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                d = json.loads(re.search(r'[{].*[}]', a, re.S)[0])
                bad = 3 * (d['people'] != people) + 3 * bool(d['stray_limb']) + 3 * bool(d['merged']) + 3 * any(h > 2 for h in d['hands'] + d['legs']) + 2 * (bool(d['child']) and pg != 'child') + (d['loaves'] != loaves) + bool(d['loaf_too_big']) + 3 * bool(d.get('short_hair'))
                S[n] = {'bad': bad, **d}
            except Exception as e: S[n] = {'bad': 99, 'error': repr(e)[:200]}
            print(n, S[n])
except Exception as e: print('KHONG DEM DUOC:', repr(e)[:400])
json.dump({'model': 'qwen', 'scores': S}, open('out/scores.json', 'w'))"""),
    ("code", """# 6. Look, and pack everything into this cell's output
import glob
from IPython.display import display, Image as Show
for pg, (people, loaves, w, h, n_, _) in JOB['pages'].items():
    o = sorted(range(1, n_ + 1), key=lambda s: S.get(f'{pg}_{s}', {}).get('bad', 50)); tw, th = w * 30 // 100, h * 30 // 100
    sheet = Image.new('RGB', (tw * min(n_, 3 if w > h else 5), th * (-(-n_ // 3) if w > h else 1)))
    for i, s in enumerate(o): c = 3 if w > h else 5; sheet.paste(Image.open(f'out/{pg}_{s}.png').resize((tw, th)), (tw * (i % c), th * (i // c)))
    print(pg, 'tot nhat truoc:', o); sheet.save('sheet.jpg', quality=70); display(Show(filename='sheet.jpg'))
R = {'scores.json': base64.b64encode(open('out/scores.json', 'rb').read()).decode()}
for f in sorted(glob.glob('out/*.png')):
    b = io.BytesIO(); Image.open(f).convert('RGB').save(b, 'JPEG', quality=85); R[os.path.basename(f)[:-3] + 'jpg'] = base64.b64encode(b.getvalue()).decode()
print(len(R), 'files', round(sum(map(len, R.values())) / 1e6, 1), 'MB', round((time.time() - T0) / 60), 'phut')
print('BOOK<' + json.dumps(R) + '>END')
print('DONE. Now: File > Save a copy in GitHub')"""),
]


def make():
    text = json.dumps(PAGES)
    used = {p.stem for p in LOOK.iterdir() if f'"{p.stem}"' in text or p.stem[:2] == "P_" and f'["{p.stem[2:]}",' in text or p.stem[:2] == "K_" and f'"@{p.stem[2:]}"' in text}
    job = {"qwen": "Qwen/Qwen-Image-Edit-2511", "fast": "lightx2v/Qwen-Image-Edit-2511-Lightning", "fast_file": "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors",
           "eye": "Qwen/Qwen3-VL-8B-Instruct", "end": END, "pages": PAGES, "ask": ASK,
           "look": {p.stem: base64.b64encode(p.read_bytes()).decode() for p in sorted(LOOK.glob("[CDKP]_*.*")) if p.stem in used}, "tools": (ROOT / "colab/collage.py").read_text(encoding="utf-8")}
    text = json.dumps(job, ensure_ascii=False)
    assert "'''" not in text
    cells = []
    for kind, src in CELLS:
        c = {"cell_type": "markdown" if kind == "md" else "code", "metadata": {}, "source": src.replace("__JOB__", text).splitlines(True)}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        cells.append(c)
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "L4", "provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
    out = ROOT / "colab/book_l4.ipynb"
    out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(out.relative_to(ROOT))


def unpack(nb, folder):
    d = json.loads(Path(nb).read_text(encoding="utf-8"))
    text = "".join("".join(o.get("text", [])) for c in d["cells"] for o in c.get("outputs", []))
    m = re.search(r"BOOK<(\{.*?\})>END", text, re.S)
    if not m:
        sys.exit("no pictures in this notebook's outputs: was it saved after the last cell ran?")
    Path(folder).mkdir(parents=True, exist_ok=True)
    for name, data in json.loads(m[1]).items():
        assert re.fullmatch(r"[\w.]+\.(jpg|mp4|json|ogg)", name), name
        (Path(folder) / name).write_bytes(base64.b64decode(data))
        print(name)


if __name__ == "__main__":
    make() if sys.argv[1] == "make" else unpack(sys.argv[2], sys.argv[3])

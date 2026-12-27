"""Constants and errors shared by every part."""

KNOW = {"none": 0, "suspects": 1, "knows": 2}
KNOW_VI = {"none": "không biết", "suspects": "nghi", "knows": "biết"}
MAX_PRESENT = 5          # as in DOC's outline items (arXiv 2212.10077)
PLANT_OPEN_STAGES = 3    # warn when a planted detail stays unpaid this many stages
SHEET_MAX_CHARS = 1500   # one screen per character
LOOK_VI = {"build": "dáng người", "face": "khuôn mặt", "marks": "dấu vết trên người", "dress": "ăn mặc",
           "habit": "thói quen"}
HOW_VI = {"saw": "tự thấy", "told": "nghe kể", "inferred": "tự suy ra", "overheard": "nghe lỏm"}
FOR_VI = {"self": "bản thân", "family": "gia đình", "friend": "bạn bè",
          "justice": "lẽ phải"}          # whom a revenge is for; each genre pack adds its own (school, lord...)
CHARGE_VI = {"+": "dương", "-": "âm"}  # McKee: a scene turns a value between its poles
DEV_VI = {"open": "đang mở", "advanced": "đã tiến", "blocked": "bị chặn", "resolved": "đã giải quyết"}
TOLD_AS = ("flashback", "flashforward")   # a scene told out of story order must say so
READER = "reader"        # the reader is a knower of its own
REPEAT_NGRAM = 8         # syllables; Vietnamese words are 1-3 syllables
OATH_ACT_VI = {"swear": "thề", "release": "được giải lời thề", "break": "bội thề"}


class CardError(Exception):
    pass

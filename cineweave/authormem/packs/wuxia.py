"""Wuxia pack: martial skills with levels (tầng), passed on by a master, a family or a manual;
grudges for the school; kinds of oath of the martial world; sect wording."""

NAME = "wuxia"
LABELS = {"power": "võ công", "power_part": "Võ công", "no_power": "chưa có võ công đáng kể",
          "reputation_in": "trên giang hồ", "reputation_head": "Danh tiếng trên giang hồ",
          "pronoun_hint": "hắn, nàng, y...", "level": "tầng"}
FOR_VI = {"school": "sư môn"}            # báo thù cho sư môn
TRANSMIT_VI = {"master": "sư truyền", "family": "gia truyền", "manual": "theo bí kíp"}
TRANSMIT_FACTION = ["master"]            # learning from a master means belonging to the sect
OATH_KINDS = {"brotherhood": "kết nghĩa", "blood_oath": "thề độc", "to_master": "lời hứa với thầy",
              "secrecy": "thề giữ bí mật môn phái"}
SKILL_FIELDS = [("transmission", "truyền thừa")]
PARTS = [("Truyền thừa, giới hạn, điểm yếu của võ công", "world/power.json",
          lambda w: [s for s in w["canon"].get("power", {}).get("skills", []) if s.get("transmission")],
          "code (bí kíp phải cầm; người học sai phái hay sai họ thì cảnh báo)")]
NOT_DEFINED = ["Thứ bậc cao thủ (không có nguồn học thuật; chờ kiểm trên tác phẩm)"]


def house_from_name(name):
    """Vietnamese and Chinese names put the family first: Khuất Bá Lâm is of the Khuất."""
    return name.split()[0] if name.split() else None


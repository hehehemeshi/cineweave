"""Pick a world's genre pack from world/meta.json: {"meta": {"genre": "wuxia"}}.

A pack is a plain module in authormem/packs/: data dicts plus a few functions. Every name is
optional; the core uses what a pack has and does nothing for what it lacks.

Data:
  LABELS          card and report wording (see LABELS below for the keys)
  FOR_VI          extra "for whom" values of a grudge (school, lord...)
  HOW_VI          extra ways of learning a secret (confession...)
  BINDING_HOW     ways of learning that bind the learner to keep the secret (confession)
  OATH_KINDS      kinds of oath: {kind: label}. When a pack has them, an oath must use one
  TRANSMIT_VI     ways a skill is passed on: {by: label}; others only warn
  TRANSMIT_FACTION  values of `by` whose learner must belong to the skill's owner_faction
  TITLES          titles that may stand before a name in a draft (Ser, Cha...)
  SKILL_FIELDS    extra fields a skill must have, else warning SKILL_SHAPE: [(field, label)]
  CHANGE_REFS     references of the pack's change types: {type: [(field, index kind)]}
  ACTOR_FIELD     who acts in the pack's change types: {type: field}
  PARTS           extra rows of the `parts` table, same shape as loader.PARTS
  NOT_DEFINED     parts the pack knows it does not have yet
Functions:
  house_from_name(name) -> str | None         a character's house when the file gives none
  index(world) -> {kind: {id: row}}           extra lookup tables, merged into the core index
  init_state(world, ix, st)                   add the pack's own state tables
  check_change(st, ch, ctx, ix, err)          extra hard rules on any change, before it applies
  after_change(st, ch, ctx, ix, err)          follow-up of a core change (a fief going back...)
  apply(st, ch, ctx, ix, err) -> bool         apply a change type the core does not know
  on_scene(sc, st, ix)                        record pack state after each scene (every replay)
  check_refs(world, ix, need)                 references made by the pack's fields
  scene_checks(world, ix, sc, st, err, warn)  per scene, state on entering it (validate only)
  world_checks(world, ix, final, err, warn)   once, after the replay
  describe(ch, ix, st) -> str | None          one card line for a pack change type
  card_blocks(world, ix, sc, st, present)     -> [(title, [lines])] extra blocks on the card
  report(world, ix, st) -> [lines]            extra sections of the state report
"""
import re
from types import SimpleNamespace

from cineweave.core.base import FOR_VI, HOW_VI
from cineweave.memory.packs import medieval, wuxia

PACKS = {"wuxia": wuxia, "medieval": medieval}
NEUTRAL = SimpleNamespace(NAME=None)       # a world that names no genre gets the core only

LABELS = {
    "power": "sức mạnh",                       # kind of entry in "not reviewed" messages
    "power_part": "Sức mạnh",                  # row of the parts table
    "no_power": "chưa có sức mạnh đáng kể",
    "level": "bậc",                            # "tầng" in wuxia; only for skills that have levels
    "reputation_in": "",                       # "tiếng trên giang hồ", "tiếng trong xứ"
    "reputation_head": "Danh tiếng",
    "pronoun_hint": "hắn, nàng...",
}


def genre_of(world):
    return world["canon"].get("meta", {}).get("genre")


def pack_of(world):
    return PACKS.get(genre_of(world), NEUTRAL)


def call(pack, name, *args, default=None):
    fn = getattr(pack, name, None)
    return fn(*args) if fn else default


def labels(pack):
    return {**LABELS, **getattr(pack, "LABELS", {})}


def for_vi(pack):
    return {**FOR_VI, **getattr(pack, "FOR_VI", {})}


def how_vi(pack):
    return {**HOW_VI, **getattr(pack, "HOW_VI", {})}


def oath_kinds(pack):
    return dict(getattr(pack, "OATH_KINDS", {}))


def banned_names(world):
    """Banned names live in one place: the world's rules.json (naming.banned_names)."""
    return sorted(set(world["canon"].get("naming", {}).get("banned_names", [])))


def titles(world):
    own = world["canon"].get("naming", {}).get("titles", [])
    return sorted(set(own) | set(getattr(pack_of(world), "TITLES", [])))


def name_hit(name, text):
    """A banned name counts only as whole words: 'Bors' does not hit 'Borsalen'."""
    return re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text) is not None


def house_of(ch, pack):
    """The house or family a character belongs to: the `house` field, else what the pack reads
    from the name (wuxia: the first word, as in Khuất Bá Lâm)."""
    return ch.get("house") or call(pack, "house_from_name", ch["name"])

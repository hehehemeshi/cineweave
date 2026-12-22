# Writing training cards for the Dunsany passages

Each passage (about 900 words of Lord Dunsany's own prose) gets one or two **cards** that say what the
passage contains. A writer model is later trained on card -> passage. You write only the card; you never
rewrite, shorten or quote-edit the passage.

## The one rule
A card field may hold only what a reader could get **from this passage alone**. No knowledge of the rest of
the book, no guesses about motives the text does not show, no names the passage does not use.

## Output: one JSON object per line, one line per passage (file `cards/batch_NN.jsonl`)

    {"row": 7005, "segments": [{"start": null, "card": {...}}, {"start": "exact words", "card": {...}}]}
    {"row": 7006, "skip": "prose poem with nobody on stage"}

- First segment: `"start": null`.
- Split a passage into two (rarely three) segments only where the scene really changes (new place, a jump in
  time, a new set of people) AND every segment keeps at least 200 words. Otherwise use one segment.
- `start` of a later segment = the first 8 to 12 words of that segment copied exactly (same punctuation,
  quotes and capitals). The phrase must occur exactly once in the passage.
- `skip` only when the passage has no one on stage at all (pure description, a list, a prose poem with no
  person or creature acting). Gods, beasts, cities spoken of as persons, and an "I" narrator all count as
  someone on stage.

## Card fields
Required: `place`, `present`, `events`. Never write `before` or `length` (code fills them).

| field | shape | notes |
|---|---|---|
| narration | "third", "first" or "frame" | first = the narrator says I; frame = third-person frame in which a character tells a long tale as I. Dunsany's narrator saying "we"/"the fields we know" is still third. |
| place | {"name", "spot"?, "detail"?} | name as the passage calls it if it names it; spot = where exactly; detail = things seen there, only from the passage |
| time | text | season, time of day, named day; only if shown |
| pov | name | whose eyes the narration follows; must be one of `present`; leave out if the narration follows no one |
| present | [{"name", "pronoun"?, "role"?}] | 1 to 8 people (or creatures, gods) on stage. Use the name the passage uses. Someone with no proper name who matters gets a descriptive name whose last word occurs in the passage ("the witch", "the old king"). A first-person narrator with no name is {"name": "the narrator", "pronoun": "I"}. No duplicate names. |
| extras | [text] | at most 6: unnamed minor people or groups ("four knights in armour") |
| mood | {name: {"in", "out"}} | feeling on entering and leaving; names must be in `present`; only when the passage shows it |
| events | [text] | 3 to 12, in order, one short plain sentence each: what happens, said plainly, not in Dunsany's imagery |
| value | {"name", "in", "out"} | optional; in and out are "+" or "-"; the thing at stake that turns (safety, hope, love, freedom) |
| uses | [text] | at most 8: objects and powers actually used |
| known | [text] | at most 6: who knows or does not know what, when it matters in the passage |

No other fields. Capitalised names inside events/known/role must occur in the passage.

## Style of the card
Plain modern English, short sentences, concrete. Keep the passage's own proper names and its own words for
things (e.g. "the fields we know", "runes"). Look at `cards/pilot.jsonl` for three finished examples.

## Check your file before you finish (run from the folder that holds memory.py)

    python3 memory.py assemble data/dunsany-books/passages_all.jsonl data/dunsany-books/cards/batch_NN.jsonl --out /tmp/check_NN.jsonl
    python3 memory.py train-pairs /tmp/check_NN.jsonl --out /tmp/pairs_NN.jsonl --lang en

Fix every line reported as LỖI (error): a `start` that is not found exactly once, a segment under 200 words
(merge it back), a missing or unknown field, a pov not in present. CẢNH BÁO (warning) lines about a name not
found in the passage: fix them when the card used a name the passage does not; a place name the passage does
not state may stay.

# Learning-loop run, 2026-12-12: story-generation papers for a story memory layer

## Step 1. Frame

**Need:** decide the structure of an external story memory for a small fine-tuned writer model: how the journey is split
into levels, how character state is tracked over time, and how the memory is generated layer by layer.

**Sources:** DOC (arXiv 2212.10077), Re3 (arXiv 2210.06774), Agents' Room (arXiv 2410.02603).

**KB before:** lookup on 2026-12-12 returned nothing on story outlines, character-state tracking or multi-agent writing
(top hits were context-engineering and unrelated course claims). The gap is the whole topic.

**Before-task:** 'Specify the journey structure, the character-state tracking and the way the memory is generated.'

**Before-answer (written before reading the papers, from search-result summaries only):**

- Journey in three levels: journey -> stage -> scene. Journey: theme question, start, end, list of stages. Stage: place,
  trial, gained, lost, realised, stakes. Scene: place, who is present, point-of-view character, list of events.
- Every event records typed changes (relation, knowledge, power, item, faction, plant/pay-off, carried memory, time). State
  tables at stage N (relation matrix, faction matrix, knowledge matrix, power per character, items, timeline, plant ledger,
  carried memories, open questions) are computed by replaying the changes; they are never written by hand.
- Character state is tracked only through those computed tables; no check of the written text against the tables other than
  'every proper noun is in the card' and 'no detail outside the card'.
- Memory is generated one layer per pass into one shared store, a later pass reads earlier ones; each entry is 'reviewed' or
  'not reviewed'; a checker runs before any scene card is cut.
- A director (frontier model or the user) selects the slice of memory for each scene and writes the scene card; the writer
  only turns the card into prose. Card format to be chosen by trying 2-3 formats.

Step 5 redoes this task with the claims the lookup returns.

## Step 4. Load

update.py ACCEPTED on 2026-12-12: 2426 claims; recall@5 120/144 (baseline 121). 60 findings added (20 per paper), all
`paper_reported`, read at L2 by three separate agents; cards pass check_card.py, folders pass validate.py.

## Step 5. After-answer (same task, using the claims the lookup returned)

- Journey in three levels: journey -> stage -> scene (DOC uses an outline tree of depth 3). A scene item carries an event
  sentence, a place and at most 5 characters present, plus the point-of-view character; the place is set at scene level only.
- Every event records typed, time-indexed changes; state tables at stage N are computed by replaying them. Character state
  given to the writer is 'facts up to this point' (as DOC does), never the full history.
- The scene card additionally carries: the previous and the next scene item, a far summary (earlier stages collapsed), a near
  summary, and the immediately preceding passage verbatim (DOC and Re3 both assemble the drafting prompt this way).
- The writer produces several drafts per scene; rule filters (repeated word sequences, wrong narrative person, names not in
  the card) remove some, and the draft most faithful to the card and most coherent with the preceding passage is kept (Re3's
  reranking step was the one whose removal hurt coherence and relevance).
- Do NOT rely on extracting facts from the written text to detect contradictions and auto-correct: Re3's attribute dictionary
  made no measurable difference and falsely flags attributes that change over time. Consistency is enforced before writing,
  on the memory, by code checks; after writing only cheap checks run.
- Memory may still be generated one layer per pass into one store, but this is a convenience, not an evidence-backed choice:
  Agents' Room does not show that its planning agents help. Entries keep a reviewed / not reviewed status and the checker
  runs before any card is cut, because DOC's authors report cascading errors from outline mistakes.
- Measure per scene: card adherence (DOC reports low leaf-level adherence) and repetition (Agents' Room section-by-section
  stories repeat far more than human ones). Test card granularity: a tighter card may cost interest (DOC, not significant).
- Unsupported by any of the three papers, kept as our own untested design: relation matrix, knowledge matrix, themes, carried
  memories, plant/pay-off ledger, and the director's selection of memory. None of the papers used a small fine-tuned writer or
  stories beyond about 3500 words.

# Learning-loop run, 2026-12-12 (second): enrich the story-world memory (option D)

## Step 1. Frame

**Need:** decide which parts of an external story-world memory for a novel (author-memory/) should be added or changed,
based on what research and craft sources show: belief representation, time scoping, event order vs telling order,
scene-level change, power-system limits, faction agendas, genre structure.

**Sources, in order:**
- A. Papers (loaded into the KB): NarraWorld (arXiv 2609.32401), DOME (arXiv 2412.13575).
- B. Craft sources (design notes only; the KB has no checker for books or blogs): McKee's own published articles,
  Sanderson's own lecture notes on his site, fabula/syuzhet via the Narrative Ontology paper (arXiv 2103.12872, may be
  loaded as a paper). No pirated copies of books.
- C. Wuxia genre scholarship (design notes; a checklist to confirm later against the author's own works).

**KB before:** DOC, Re3, Agents' Room (loaded 2026-12-12) cover outlines, prompt assembly and character facts; the
fiction-writing course covers the six foundational blocks. Nothing on per-character beliefs, temporal facts, telling
order, scene value change, power limits, faction agendas or wuxia structure.

**Before-task:** 'List the changes to author-memory that the sources justify, each with the memory part it touches,
whether it adds a field, a check or a restructuring, and the evidence behind it.'

**Before-answer (written from search snippets and two abstracts, 2026-12-12):**
- Per-character beliefs, including false ones, as a separate view (NarraWorld abstract).
- Time-scoped world facts with start and end (DOME abstract: temporal knowledge graph).
- Separate story-time order from telling order, to allow flashbacks (fabula/syuzhet).
- Each scene turns one value between poles at a turning point, tied to theme or anti-theme (McKee, secondary summaries).
- Power: add limitations (cannot do) and weaknesses (exploitable) next to costs (Sanderson, Coppermind wiki).
- Factions: goals with progress clocks that advance offscreen (Blades in the Dark, blog commentary).
- Wuxia: orthodox/unorthodox alignment, sect hierarchy and succession, ranking lists, school feuds (blogs).
- Retrieval under a token budget to keep the scene card short (NarraWorld abstract).
- Traceability of memory entries to source text spans when extracting from the author's corpus (NarraWorld abstract).

## Step 2-4. Studied and loaded

- A: NarraWorld (2609.32401, L2, ~83%), DOME (2412.13575, L2, ~91%); B: Castricato et al. (2103.12872, L3, theory, no
  measurement). update.py ACCEPTED 2026-12-12: 2478 claims; recall@5 120/144 (baseline 121).
- B design notes (not loaded): McKee's own site page "Do your scenes turn?"; Sanderson's own essay on the second law and
  his 2025 lecture notes. McKee's book was not read (no legitimate free copy).
- C design notes (not loaded): Yin-Jen Chen, Roaming Nüxia (UVic MA thesis, 2017); Jin Yong's 1957 essay in English
  translation (Substack repost); Chen Pingyuan's Cambridge introduction (personal preface only). The UC dissertation could
  not be fetched: the sandbox refuses connections to escholarship.org.

## Step 5. After-answer

Written as author-memory/research/2026-12-12-de-xuat-thay-doi.md (18 proposed changes with source and confidence,
plus a before/after comparison). Changes against the before-answer: DOME's "temporal KG" turned out to be untyped
chapter-indexed quadruples; McKee's link of scene value to theme is not on his page and was dropped; ranking lists have
no scholarly support in what was read; new items: reader as a knower, two-way debt ledger (bao en / bao chou),
transmission of skills, reputation vs true alignment, developments with status, Jin Yong's warning to prioritise
character over sect detail.

## Reading lessons

- arXiv HTML drops prompt figures; schema details may exist only in paper.html, or only as images (DOME).
- Table-row quotes pass check_card.py only with " | " between cells, as paper.txt keeps them.
- A search snippet attributed arXiv 2103.12872 to the Narrative Ontology (Meghini et al.); it is a different paper
  (Castricato et al.). Check the paper's own header before planning a read.
- WebFetch could not decompress two PDFs; a stdlib FlateDecode extractor recovered readable text.

---
name: deslop-design
description: Strips the AI "tells" that make a page, app, deck or document look AI-generated - gradient heroes, glass cards, rounded-2xl, centred stacks, emoji icons, fake proof, accent rails, and em-dash / "not just X, it's Y" / hype copy. The fix is never another default - a choice the subject justifies. Use before publishing, or when it "looks AI-made", "reads like ChatGPT", or someone says "de-slop" it.
when_to_use: Before publishing any page, app, deck or document, or in a design or copy review. Mechanics are in design-practice (artifact-design for Artifacts); long-form prose in humanize-science-writing.
---

# De-slop design

Why a page reads as AI-made, and how to fix it - across what the eye sees and what it reads. This is the catalogue and
the pre-publish pass; the mechanics behind each fix live in the skills named beside it.

Slop is what is left when nobody checked and nobody chose. The standing check sits in CLAUDE.md and covers all work:
is it true, does it say one thing, was it chosen. This skill serves the third question for what the eye sees and
reads; truth is the citations skill, the thread is storytelling. The principle under all three is stated in full in
deslop-music, which does this job for sound.

## Gotchas

- **Reading a tell as a verdict.** A tell is evidence of a default nobody chose, not proof a model made the page - a
  person reaching for the same stock setup leaves the same marks. It reads as AI because a reader has seen it on a
  thousand generated pages, so it says "no one here decided."
- **Swapping one default for a nicer default.** Yesterday's tasteful fix becomes today's tell: cream-and-terracotta
  ("the Claude look"), a lone italic serif word on beige with tiny grey text. The fix is a choice the subject justifies
  - its brief, its field, its own hero art - not the next stock palette.
- **Passing every check and still looking generated.** The real test is the silhouette: shrink the page to a grey block
  outline, or squint. Could it be any product's page? Give it one thing only this subject would have.
- **Chasing a lone tell.** A gradient used once on purpose reads as taste; six defaults in one view reads as a template.
  Count the stack before reworking.
- **Restating mechanics that live elsewhere.** This skill carries the catalogue, the judgement and the audit; palette,
  layout and type mechanics are design-practice (artifact-design for Artifacts), long-form prose is
  humanize-science-writing and prose-voice, and custom picks live in a `<name>-style`. Reference them, rather
  than restating them.

## Visual tells -> fixes

**Colour**
- **Purple/indigo-to-blue gradient hero, and gradient headline text** (`bg-clip-text` from-indigo to-purple): the
  single most-recognised tell - the untouched Tailwind/shadcn accent. Fix: one brand colour drawn from the subject or
  its art; solid headline ink (design-practice, draw the palette from the work).
- **An AI-default palette**: cream with terracotta/rust, dark slate with neon purple, near-black with one acid accent -
  what a model reaches for when no palette is set. Fix: pick from brief or subject; land on these only if it truly
  calls for them (design-practice P7 carries this).
- **Glow, orbs, bokeh and drop-shadow soup**: decoration no content asked for. Fix: a plain background with real
  content behind the headline (a screenshot, a figure); borders and contrast over shadows.

**Type**
- **One ubiquitous sans everywhere** (Inter, Geist, the system stack), or a face declared in CSS but never loaded.
  Fix: a face chosen for the subject, two families at most.
- **One italic serif word dropped into a sans headline** plus a marker-pen underline: a borrowed flourish. Fix: one
  heading face, no mid-sentence switches.

**Layout**
- **The 50/50 hero** (left text, right image) and a centred stack of full-width sections. Fix: open with what the
  reader came for; for news, docs, dashboards, tools and resumes skip the hero; break the stack with asymmetry
  (design-practice owns this).
- **Centred everything, a row of exactly three feature cards, the stock section order** (hero, logos, features, stats,
  pricing, CTA). Fix: let the content set the structure; comparables are rows in a table, not cards.
- **Nested cards and bento grids of rounded boxes.** Fix: a card only for one-off content; one small radius.

**Components and surface**
- **`rounded-2xl` and `shadow-lg` on everything; glassmorphism** (`backdrop-blur`). Fix: one small radius (4-6px),
  real borders, no hover-lift on things that don't click.
- **A coloured accent rail down a card's left edge; decorative chips and badges.** Fix: carry a category by a coloured
  dot plus a coloured label, not a bar; a chip only where the reader acts on it; an edge stripe or accent bar is itself a
  stock flourish.
- **A wall of buttons; rows mixing links-out with action buttons; more than one primary CTA.** Fix: one primary action
  per block, secondary actions as quiet underlined links; keep navigation links apart from action buttons.

**Motion**
- **The same fade-up on every section, count-up stats, typing headlines, hover-lift on every card, an auto-scrolling
  logo marquee** - and reduced-motion ignored. Fix: one motion idea, used where it means something; honour
  `prefers-reduced-motion` (one transition, one style).

**Icons, proof and imagery**
- **Emoji as icons, the sparkle for "AI", an icon-in-a-rounded-square on every row, the worn Lucide set.** Fix: one
  icon set at one stroke width; a mark only where it shows what words can't (design-practice, a mark earns its place).
- **An eyebrow kicker above every heading, `01`/`02` section-number prefixes, fake "LIVE"/"SCROLL" cues, a pulsing
  "all systems operational" dot.** Fix: cut any cue nothing is actually doing.
- **Fake proof**: "trusted by 10,000+ teams", unsourced counters, a marquee of logos that aren't customers, invented
  testimonials, five-star rows, placeholder avatars. Fix: one real, sourced quote beats six invented; remove anything
  unwired (citations: no claim outruns its evidence).

## Copy tells -> fixes

Long-form prose is humanize-science-writing and prose-voice; this is the short, high-signal set for UI and marketing copy.

- **The em-dash lean** - paired em-dashes around every aside. Weak alone (good writers use them), strong in a stack.
  Fix: mix the punctuation; keep an em-dash where a turn needs one.
- **"Not just X - it's Y", "it's not just... it's...", the symmetrical triplet, claim-then-"but".** Fix: say the thing
  once, plainly.
- **Hype and filler**: elevate, seamless, powerful, unlock, robust, "at scale", "10x", delve. Read the line aloud - if
  it fits any product's page, rewrite it to name this one.
- **Generic CTA labels** ("Get started", "Learn more") with an arrow on every button. Fix: label the real action
  ("Read the method", "See the data").

## When a tell is fine

- **The subject genuinely calls for it.** A music-viz or crypto piece may want glow; a retro-terminal piece may want
  the mono stack; a brand whose colour is indigo keeps indigo.
- **The test is the reason, not the mark.** A choice passes when it is justified (the subject chose it), coherent (fits
  the one look), consistent (the same choice in every view), and not a second-order default (not a stock "tasteful"
  move on autopilot). Used once on purpose, a tell reads as a decision; everywhere, as a template.
- **Over-correcting is its own tell.** Stripping every em-dash, flattening every colour to grey, banning all motion,
  defaulting to beige-serif-tiny-text - each move reads as machine-scrubbed. Cut to a choice, not to a void.

## The pre-publish de-slop pass

A quick read before anything ships. Run it on the rendered page.

1. **Silhouette / squint.** Shrink the page to a grey block outline, or squint. Could it be any product's page? If so,
   the structure is a template - give it one thing only this subject would have.
2. **Colour and surface.** Grep the source for gradient text, indigo/violet hexes, `backdrop-blur` and `box-shadow`;
   each stays only if the subject chose it. Run design-practice's `design_budget.py` (shadows 0, gradients 0 by default).
3. **Type.** Two families at most, each chosen; no face declared-but-unloaded; no mid-headline switch.
4. **Layout.** No 50/50 hero on a docs/news/tool page; one primary action per block; comparables as rows; one small radius.
5. **Motion.** One idea; `prefers-reduced-motion` honoured.
6. **Proof.** Every number, logo and quote is real and sourced, or it goes (citations).
7. **Copy.** Read the hero and section heads aloud; rewrite any line that fits any page. Mix the punctuation.
8. **Count the stack.** One tell on purpose is fine; six defaults in one view is the signal - that view is the one to rework.

Then measure legibility with page-legibility-check, and for a person read their `<name>-style` for their own picks.

**Brief the model up front.** When you hand a page to a model, name the subject's palette, faces, layout idea and one
signature detail, and list what is off unless asked (gradient text, default indigo, glass, emoji icons, invented proof).
Defaults drift, so this ban-list is a living note - a starting one is in
[references/sources.md](references/sources.md).

## Sources

The discourse this is built on, with URLs and what is opinion versus checkable:
[references/sources.md](references/sources.md) (2026-12-01).

## Provenance

Built 2026-12-01 from the current de-slop discourse - `avoid-ai-design` and its `avoid-ai-writing` counterpart, the
Slopstrap parody-CSS catalogue, and the "why every AI site looks the same" genre - and from design-practice's own
tells line (Google `gemini-frontend-design`, 2026-11-28). The catalogue, the judgement and the audit live here;
mechanics stay in design-practice (artifact-design for Artifacts), long-form prose in humanize-science-writing and
prose-voice, and custom de-slop picks in a `<name>-style`.

---
name: humanize-science-writing
description: Makes long-form science and technical writing read like a person wrote it, without losing rigour - blog posts, explainers, preprint-style pages, essays, newsletters and X articles - with a reviewer script for cohesion, rhythm, argument and AI-style signals. Use when drafting or revising one, or when asked to "humanize", "make it less AI", "make it readable", "make it compelling" or "check the argument or flow".
when_to_use: Before publishing long-form science text; after a big rewrite; when a reader says it is hard to follow or sounds machine-written. Single posts go to viral-tweet, voice to prose-voice.
---

# Humanize science writing

Everything below is a practice good writers use most of the time and break on purpose some of the time. Orwell ended
his six rules with the one that matters most: break any of them sooner than write something ugly. The reviewer script
gives signals to look at; you make the call. Nine principles come first; every rule below is a case of one, tagged P1
to P9. Long cases and the words behind them: [references/cases.md](references/cases.md).

## Principles

1. **Integrity first.** Every fact, name, number and quote survives a rewrite; the author's voice beats any metric.
2. **Know the argument in one sentence, and write for one reader.** A smart outsider, shown the thing, then told.
3. **Characters as subjects, actions as verbs, news last.** Who does what, the verb early, the point in the stress spot.
4. **Vary the shapes.** A run of one sentence shape, one length or one mark is the clearest machine tell.
5. **Evidence beside every claim.** Sureness said once, at the claim; limits and blanks said plainly.
6. **The particular over the generic.** A name, a date, a number, a person; a flagged word gets its missing specific.
7. **Meet it before naming it.** Example or play first, then the name; one analogy, then the real system.
8. **Depth in layers.** A short main read; every fold a deep dive that stands alone; cut structure before sentences.
9. **Signals guide; the reader decides.** Measure, then read it aloud; a number that stays put for a reason is fine.

Where they come from: P2 is Pinker's classic style and curse of knowledge, P3 Williams, Sword and Gopen and Swan, P4
Graham's read-aloud test, P9 Orwell's sixth rule (sources in Provenance). Owned elsewhere: the arc, opening, close and
the order a reader builds understanding (storytelling); warmth and wit (prose-voice); each fact once (design-practice
P2); the field's own words (field-vocabulary, with a checker).

## Gotchas

- **An acronym introduced only in the glossary or a figure** (P7): a reader meets "peptide API" in a supplement figure
  and has to ask (a peptide explainer, 2026-11-22). The first use in reading order, labels, captions and supplements
  included, carries the full term then the short form (§3c); the script compares first use against first full form.
- **A score improves while the voice flattens** (P1): integrity wins over every metric.
- **A flagged AI word swapped for a synonym** (P6): the problem stays; add the missing specific (§5).
- **Every em dash stripped** (P4): an over-correction; keep one where a turn needs it, and follow an author who leaves
  them out (§2).
- **"I" in a science post from an author who writes "we"** (P2): choose grammatical person on purpose (§2).
- **Colon counts on target while 50-word run-ons remain** (P4): judge sentence shapes, not only the count (§2).

## Integrity first (the one thing that isn't a style choice)

- **A rewrite keeps every fact, name, number and quote** (P1) from the source or the author.
- **The author's voice stays** (P1), even when a metric would score a flatter version higher.
- **Detectors are not verdicts** (P9); they misfire both ways.

## 1 · Measure first

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/review_prose.py <file.html|.md|.txt> [--main] [--captions] [--json]
```

`--main` skips collapsed `<details>` (supplements) so the numbers describe the main read. The report covers:

- **legibility and rhythm:** sentence length and spread, runs of same-length sentences, grade level, long words,
  nominalisations, passives, the punctuation mix, the longest sentences, and terms bolded as definitions but used
  earlier;
- **cohesion:** the share of sentences that pick up a word or connective from the one before, and the cold sentence and
  paragraph starts;
- **argument:** a concrete hook, question headings, the share of sentences carrying evidence, hedges, overclaims,
  stated limits, and a callback from opening to ending;
- **style signals:** AI vocabulary, negative parallelism, vague attribution, significance inflation, chatbot
  leftovers, X, Y and Z lists (lists of names are skipped), and short forms not expanded at first use.

Reference points measured with this script (2026-10-20). They show a feel for range, not targets:

| text | words | mean sentence | spread | grade | linked | evidence | hedges /100 | passives /100 | lists /100 |
|---|---|---|---|---|---|---|---|---|---|
| Karpathy, *Unreasonable Effectiveness of RNNs* (2015, went viral, human) | 5,902 | 19.8 | 12.3 | 10.9 | 70% | 18% | 8.7 | 10 | 1.7 |
| An essay, published | 2,547 | 15.9 | 9.5 | 9.3 | 46% | 25% | 4.4 | 6 | 1.9 |
| Its first draft, main read before rewrite | 1,255 | 16.5 | 9.9 | 8.6 | 63% | 46% | 1.3 | 20 | 9.2 |
| Same post after a first rewrite, which its author found flat | 1,504 | 14.3 | 7.1 | 7.1 | 56% | 41% | 1.9 | 7 | 7.6 |

- **Let the numbers guide, and the reader decide** (P9): clarity and flair pull against each other only when every
  sentence is trimmed to one size. Keep long, rolling sentences beside short beats and a few vivid specifics in each
  section; when grade level and spread both drop, read it aloud for flatness (an essay, 2026-10-20).
- **Machine prose shows as a cluster** (P4): human prose trips single signals too (Karpathy has a "not only ... but").
  Look for many signals in one paragraph, a flat rhythm, one mark doing all the work, and claims with no specifics.

## 2 · What good human writers do

### Before the first sentence

- **Know what you think** (P2): write the argument as one sentence, then a reverse outline, one line per paragraph
  saying what it adds.
- **Write for one reader** (P2): the better you know a subject, the harder it is to picture not knowing it (Pinker).
  Choose one smart reader from outside the field, and test on a real one if you can.
- **Show the reader something** (P2): a conversation between equals, the writer pointing at something in the world.
  Show first, then name it, then formalise it.

### Sentences

- **Characters as subjects, actions as verbs** (P3, Williams): "The census places 175 models" beats "175 models are
  placed by the census".
- **Wake the zombie nouns** (P3, Sword): "the regulation of" becomes "regulates"; keep a nominalisation that names a
  real idea (adaptation, multistability).
- **Old information first, news last** (P3, Gopen and Swan): open on what the reader holds, end on what is new, where
  readers look for the point.
- **Get to the verb fast** (P3): long openers and subject-verb interruptions only where they earn it.
- **The short, plain word when it does the job** (P3, Orwell), jargon only when it is the subject.
- **Cut clutter, keep warmth** (P6, Zinsser): remove what does no work, keep the voice, the specifics and the asides.
- **Grammatical person on purpose** (P2): in science writing the work as subject ("this post tests") or "we" reads as
  scientific and active; "I" suits personal essays. Follow the author; a style skill may narrow it.

### Rhythm and punctuation

- **Vary the structure, not only the length** (P4): prose reads alike when one shape repeats, most often "X: a, b and
  c". Mix a question and its answer, a short beat after a long line, a conditional, a turn on "but" or "so", news
  last. Colons per 100 sentences is a quick signal (an essay, 2026-10-25: 27 to 15).
- **Vary sentence length** (P4): a short sentence after two long ones lands like a beat; runs of one length are the
  clearest mechanical tell.
- **Use the whole kit** (P4): an em dash is a turn said aloud, parentheses whisper, a colon promises, a semicolon joins
  two halves of one thought. Machine writing leans on one mark, often paired em dashes; use a dash where a turn needs
  one.
- **Read it aloud** (P9, Graham): rewrite until you would say it to a friend; out of breath, split the sentence.

### Paragraphs and argument

- **One job per paragraph** (P2): the reverse outline exposes paragraphs that do nothing or two things.
- **Evidence beside every claim** (P5): a number, figure or citation within a sentence or two; sureness said once, at
  the claim.
- **Name the limits** (P5), and the result that would change your mind.
- **Say what an empty region says** (P5): when a table or map has blanks, say what they mean at face value, what
  would fill them and what would retire the axis; a table that can lose an axis can be tested. Then say what each
  blank would do if it existed (loop table, 2026-10-25; cases.md).
- **Tell the honest failure** (P5) as a story beat with a before and an after; it builds more trust than any claim.
- **Explain the proofs you lean on** (P7): what the theorem says, the idea in one sentence, what it does not say
  (cases.md). Methods read the same way: a plain lead sentence before each dense paragraph, the intuition beside each
  formal condition.

### Voice

- **Keep the writer's quirks** (P1): match a sample's rhythm, grammatical person and humour (a blog, posts, notes).
- **Earn opinions with specifics** (P6), then state them without hedging.
- **The particular over the generic** (P6): a name, a date, a number, an object the reader can picture.
- **Real people carry a step** (P6): a scientist or philosopher whose verified act or short line does a step's work,
  one per chapter at most (an essay, 2026-10-26: Maxwell's governors for the brake).

## 3 · Moves that help science writing travel

- **Warmth, wit and a person on the page** follow prose-voice, once the argument is clear.
- **The arc, opening and close follow storytelling**: one concrete event or the reader's own question, carried
  through, closed with a callback and one next step. What follows is how science writing in particular travels.
- **The payoff near the top** (P8): a short summary or scorecard, then the story; Anthropic's *On the Biology of a
  Large Language Model* gives contents, an early scope note and headings that state findings.
- **Let the reader push the system before you name the property** (P7): a toy example (Karpathy's "hello"), a slider,
  a clickable figure; Ciechanowski's explainers are figure-first throughout.
- **One everyday analogy per hard idea, then the real thing** (P7): after the toy, a real system the field knows,
  drawn in the field's visual language, with a reference (the ring toy, then the circadian clock; cases.md).
- **Each worked example gets its own chapter, told as a story** (P7): the organism's problem in plain words, the
  mechanism, the control in the reader's hands, then three one-line readings (shape, pattern, function). One
  metaphor and at most one dry joke a chapter; a frame chapter names the three readings first (an essay,
  2026-10-25).
- **Say what it is for, three ways** (P6): the field, people, technology, borrowing the analogue's track record where
  one exists (Mendeleev's eka-silicon became germanium; cases.md).
- **One name per thing, kept** (P6).
- **Show your work** (P5): open code, one command to reproduce, the data a click away.
- **Set the work in its foundations** (P5): name and cite what it builds on.
- **To cut by a third, cut structure before sentences** (P8): merge chapters that tell one story, move a point to
  where its evidence sits, let grouped contents replace any preview, drop paragraphs that restate a figure; then
  tighten, keeping every fact in folds (an essay, 2026-10-25: 7,153 to 3,875 words, no citation lost). The cheapest
  structural cut is a section another page already owns, checked file by file first; stitching clauses with colons
  and dashes reads shorter and lands harder (a README, 2026-11-21; cases.md).
- **Balance breadth and depth** (P8): a 5 to 12 minute main read with 5 or 6 figures, methods and caveats a click
  away; budget and measure three layers: main read, folds open, supplements (an essay, 2026-11-19).
- **A fold is a deep dive that stands alone, or it is not a fold** (P8): a takeaway title, the reasoning behind one
  claim, enough context to read cold. A stub is inlined, merged or cut; a definition the next section leans on never
  sits in one; a cut that moves depth to a supplement moves its label too (an essay, 2026-11-29: 9/34
  folds were stubs).
- **The field's own words** (P7): practitioners' vocabulary over names coined while building (a DJ says playlist and
  transition, not crate and seam); field-vocabulary has a checker.
- **Each fact once** (design-practice P2): a title, lede and caption that repeat each other cost three reads.
- **Story first, methods in an appendix** (P8): for a system or pipeline page, a short plain story in steps (what goes
  in, what happens, how a person judges, what comes out), one figure a step, no formulas; every full method folded
  below with a one-line summary.

## 3b · Secondary moves

Moves borrowed from other writing skills and explainers, worth trying once the above is done:
[references/secondary-moves.md](references/secondary-moves.md).

## 3c · Scaffolding for a general reader

A post can pass every reviewer check and still read as shiny surface to someone outside the field, because the first
screen asks for every term at once (an essay; cases.md). The fix is structural:

- **One idea per step, each by example or play before its name** (P7): let the reader flip a ring's arrows and see it
  tick, then say "odd brakes make a clock".
- **A vocabulary budget for the main read** (P7): list every term it introduces and halve it; aliases and formal names
  (integrator, H1, SBML) go to figures, captions or supplements.
- **Withhold the reveal until the reader can see it** (P7): build the table in front of them (2 × 2, 3 × 3, 4 × 4),
  then ask them to look before reading on; a summary up top promises the shape without spelling it out.
- **The field's order** (storytelling): in biology, structure before function, a familiar example before the biology,
  the data before the finding: the data, their structure, the hypothesis, the test, the surprise, the pipeline drawn as
  a flow (an essay, 2026-11-19).
- **Surprise and correction as beats** (P5): one circuit that lands in four places; one bug found and fixed.
- **As clearly as you would say it to a friend** (P7): if a spoken summary lands and the page does not, rewrite from
  the summary: one everyday picture per idea (a thermostat for negative feedback), the field's name after it,
  formulas and side cases in folds (an essay, 2026-10-25: grade 7.6 to 6.7 at the same read time).
- **Introduce An Acronym (AA), then use AA** (P7): the first time a short form appears in prose, the phrase in full and
  the short form in brackets, then the short form from then on. Gene, protein and receptor symbols (VEGFR2, AMPK,
  trkB) are names and stay unexpanded. A figure label has no room, so short forms met only on drawings go in the
  glossary. One spelling (DPP-4 or DPP-IV), except inside a quotation. Use only short forms the field uses; an
  invented one fails the lookup and may collide. `review_prose.py` lists each short form and whether its first prose
  use was expanded (a peptide explainer, 2026-11-19).
- **One governing metaphor carries the arc** (P7), such as a map with blank regions, surveyed, with one small analogy
  per hard idea inside it.

## 4 · Reading passes

0. **Scale** (P9): a "thorough check" asks for a revision. Before editing, set targets that can fail: which paragraphs
   get rewritten, a word budget for the main read, the structural change. Draft in one pass, then measure the word
   count and the size of the word diff, and cut again (work-practice §1; an essay, 2026-10-26: about 20 tweaks grew
   the main read by 190 words).
1. **Argument** (P2): the one-sentence argument, the reverse outline, the question each paragraph serves.
2. **Cohesion** (P3): go through every cold start the reviewer lists; keep the deliberate turns, bridge the rest with a
   word the reader already has.
3. **Legibility** (P3, P7): split the longest sentences, wake zombie nouns, define each term at first use (picture,
   then name, then formal term), break flat runs.
4. **Evidence** (P5): every claim has its support nearby, hedges sit where real doubt is, overclaims are cut back.
5. **Voice** (P6): read it aloud, match the author's sample, replace generic phrasing with specifics.
6. **Re-run the reviewer and compare** (P9): numbers should move toward the reference range; one that stays put for a
   good reason is fine.

## 5 · Style signals worth a second look

From Wikipedia's *Signs of AI writing* (WikiProject AI Cleanup) and common chatbot leftovers (P4, P6):

- inflated significance ("stands as a testament", "plays a pivotal role");
- the AI vocabulary cluster (delve, tapestry, intricate, showcase, foster, landscape);
- negative parallelism ("not just X, but Y");
- reflexive lists of three;
- count-pair headlines ("One cell, nine addresses"): say the finding in plain words (a peptide explainer, 2026-11-05);
- vague attribution ("experts say");
- "-ing" tails ("highlighting its importance");
- bolded inline headers and emoji as formatting;
- leftovers ("I hope this helps", "in conclusion");
- the "that is X" verdict sentence ("That is the point.") and its twin "This is X": once in a piece at most; "that's"
  reads human, or cut the verdict and let the sentence before it land (2026-11-19);
- its relatives, each fine once and a tell in a cluster: the colon or question reveal ("The result? X."), "Here's the
  thing", "It's worth noting", "In other words", "the real X is Y", stacked one-word fragments, and soft intensifiers
  (quietly, deeply, truly, genuinely).

When one turns up, fix what is underneath, usually a missing specific; a synonym changes nothing.

## Provenance

Built 2026-10-20 while revising an essay. The author asked how to humanize
scientific blog writing, wanted strategies rather than hard rules, and asked for cohesion, legibility and argument
checks. Later that day: "some em dashes ok, remember no hard rules ... synthesize best human writing practices", which
led to section 2, a punctuation mix in place of an em-dash count, and the rhythm check. 2026-12-01: restructured
principle-first, nine principles with every rule tagged to one, long cases and quotes moved to references/cases.md.

Sources:

- Gopen and Swan, "The Science of Scientific Writing" (*American Scientist*, 1990);
- Orwell, "Politics and the English Language" (1946), six rules;
- Pinker, *The Sense of Style* (2014): classic style and the curse of knowledge;
- Williams, *Style: Lessons in Clarity and Grace*: characters and actions;
- Sword, "Zombie Nouns" (*New York Times*, 2012);
- Zinsser, *On Writing Well*: clutter, humanity and warmth;
- Paul Graham, "Write Simply" (2021);
- Wikipedia, *Signs of AI writing*, and skills built on it (blader/humanizer, stop-slop);
- the worked examples named in section 3;
- other writing skills seen in marketplace listings (davila7/claude-code-templates scientific-writing, K-Dense-AI
  claude-scientific-skills), read as listings and not installed.

The reviewer was validated on three different texts (the table above), including human-written prose it had never
seen. The list-of-three check was refined after it counted author lists ("Baudier, Fages and Soliman") as reflexive
triads.

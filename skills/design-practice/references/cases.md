# Design practice: the cases

The long form of each case in SKILL.md, grouped by the principle it shows, with the words it came from. SKILL.md keeps
the rule and a few words of each case; read this when a rule needs its full story, or when filing a new case
(capture-lesson §2: most new cases fold under one of these principles).

## P1. Every element earns its place

- **Passing every check is not a design** (Gotchas). a peptide explainer, 2026-11-05: five builds passed legibility while
  each fix added a device (a hint pill, a linked key, a rail, a boxed lede). The page had 55 colours, 9 sizes, 132
  classes and 17 shadows; rebuilt to 21, 6, 17 and 0. Then: "still a mess ... lots of great AI-designed front ends".
- **Three summary numbers at most** (Numbers). A DJ tool's set block, 2026-11-06, ex. a row of summary metrics cut to
  three. For a DJ set: track count, length, tempo arc.
- **A number lives in its sentence** (Numbers). A peptide explainer, 2026-11-06, ex. stat tiles on a page of chapters
  read as random summaries; the numbers moved into the storytelling paragraphs.
- **A byline carries who, where, when** (Text). A peptide explainer, 2026-11-05, ex. author, organisation, contact and
  date kept; figure counts dropped.
- **A mark earns its place by meaning** (Icons). An open call's about page, 2026-11-19: 48 dot glyphs were added to
  fill every screen; 31 were cut as busy rather than useful, and code got the real GitHub icon.
- **Count every colour, the host's too** (Colour). claude-code-learns README, 2026-10-25: four colour families became
  three; Primer green matched the TIP alert; Mermaid's default lavender was replaced by set fills.

## P2. One thing, one form

- **Say each fact once** (Text). A DJ studio, 2026-10-24 and 10-26, ex. information revealed once, at the right place.
  A song's graph was drawn in its row and again in a list (the row kept it); play sat at the top and in a bottom bar
  (one kept); a transition's number sat on its node, title, player and tips (it gave way to its place and two tracks,
  the number kept for aria and keys). An "about" line under a switch already labelled human / algorithm went. A verdict
  told by chip, pressed button, letter and inset bar kept the one or two the reader acts on. An essay, 2026-10-25: a
  result told five times, and the same geometry drawn twice in one tile.
- **A mark every row shares goes** (Text). A DJ tool's Recommended table, 2026-10-27, ex. a "to buy $1.49 each" label
  repeated on every row over one list, and a to-buy ring on every recommendation.
- **A key carries only what the drawing does not label** (Text). A peptide explainer, 2026-11-05: a label read "Gi/o
  not activated / inhibitory signalling absent", two lines saying one thing.
- **A thumbnail repeating the text beside it goes** (Text). A DJ tool, 2026-11-06: the studio title names both keys (4A
  → 4A), so the 55 px key wheel, too small to read, went. The full wheel stays in the clash card.
- **Siblings share one form of words** (Text). claude-code-learns README, 2026-11-21, ex. table headers in mixed forms
  (one with a parenthesis, one capitalised, one lowercase) brought to one minimal one-line style. Four tables ran
  "practice (source)", "What it is for" and "you say" side by side; one header with a parenthesis among plain ones
  breaks the row as surely as one card in a different font. 16 tables fixed.
- **One title and description style** (Text). An art doc, 2026-10-26, ex. sections with mixed title and description
  styles.
- **Items in one list carry the same parts** (Text). An open call's about page, 2026-11-19, ex. some items had subtext
  and some did not.
- **Numbers in one style** (Text). An art doc, 2026-10-26, ex. spelled and written numbers settled by standard
  practice. A DJ tool's to-buy page, 2026-11-03: units kept on the same line as their digits.
- **One symbol per thing** (Text). A periodic table of loops first used Ck (clock), Cc and Pu. Ck and Cc already meant
  CaMKII and cell cycle in the essay's key, and Pu is plutonium, so they became Tk, Tw and Ps. check_symbols.py was
  validated on that table and on the essay's example key, where 7 of 23 codes were chemical symbols (Ag, Al, Am, Cr,
  Hg, Hs, Sg).
- **One outline style per role** (Text). An art piece, 2026-10-26: gold marked the new dream, and a moodboard pick wore
  the same colour. The pick became a dashed bone outline.
- **One icon per thing** (Icons). Loop essay frame figure, 2026-10-25: a node listing remember, keep time, steer became
  a flag, a clock and a compass with the words beneath; the icons travelled to the chips under each circuit. An art
  piece's feed, 2026-10-26, ex. icons made consistent so they connect the pieces: one circled icon per step on the
  ring, the step's row and the intro, lit together.
- **A link shows where it goes** (Composition). 2026-10-26: "2 v[er]itas  example.github.io/still-life
  ↗", not "Still Life  open the site ↗" ("de-duplicated, link, show url. make sure using good fit url").
- **One meaning per colour** (Colour). A pitch deck: once pink meant lab 2, a pink label read "lab 2", with the word
  "you" spoken rather than written. An art piece's feed, 2026-10-26: gold was for scale, "chosen" and dream B, yet
  coloured callout rules, the loop ring and step markers. A pitch deck the same day, ex. pink for the outlier and green
  for the larger field: headline accents, card stripes, corner glows and links had worn the outlier's pink.
- **A companion page wears the app's code** (Colour). a DJ tool's about page, 2026-11-03: the studio says rose = kept and
  slate = to review, yet the about page painted deck A slate, deck B rose and lit headline phrases in rose ("use same
  color as studio, balance colors, use colors logically"); four deck-coloured figures and seven lit headlines. The
  census there: `accent_census.py PAGE.html --accent ec3c6e=rose --accent 8da4bc=slate`.
- **Fit a palette inside its look** (Colour). a peptide explainer's palette, 2026-11-21: three families by biology, searched
  from the electric palette after a free fit drifted off it.
- **The chosen colours** (Colour). A pitch deck, 04c, 2026-10-26, ex. a red ring outside the colour guide; the flagged
  batches' rings went to the guide's pink.

## P3. Nothing leaves the reader asking "of what?"

- **Every table says what it is** (Text). An essay, 2026-11-19, ex. a table with no header and long column titles. The
  title became "Who has tried to tabulate biology, and how each attempt holds up"; headers "counts", "misses",
  "evidence", "disease", in place of "what it says about treatment".
- **A fraction names its whole** (Numbers). an open call's about page, 2026-11-19: "3/8 of what? what makes them
  different?".
- **Say where a derived number comes from** (Text). A pitch deck, 2026-10-25, ex. a reader left asking where the
  numbers come from and what a plate is. "3,773 numbers" became "3,773 measurements of each image: size, shape,
  brightness, texture".
- **Every timing says per what** (Text). an art piece: "about 3 s a dream", "0.76 s a frame"; a bare "about 3 s" left the
  reader asking.
- **Illustrate the nouns a stranger meets first** (Text). A pitch deck slide 04, 2026-10-25: well, "one dish of cells";
  plate, "384 wells, imaged together"; lab, "one site, its own cells". A drug-mechanism deck, 2026-10-27, ex. N+ left
  unexplained; glossed as charged nitrogen where it first appears and drawn as N⁺H with its partner Asp147 carrying a
  minus. A DJ tool's process page, 2026-10-27, ex. a wordy method section; four text cards became four drawn tiles.
- **A borrowed finding names its author** (Text). A pitch deck, 06a, 2026-10-25: the source lived only in the PDF, and
  a reader asked who the author was. On the slide: "not directly comparable between imaging sites", EU-OPENSCREEN, four
  sites, 2025.

## P4. Meaning in the medium that carries it, words last

- **Short ledes, data over prose** (Text). A DJ tool, 2026-10-26 and 10-27, ex. summaries as simple plots, a bold
  one-sentence takeaway before the detail. A DJ tool's swap list, 2026-11-03, ex. a rank order told in paragraphs,
  shown instead.
- **A grid holds phrases** (Text). A peptide explainer, 2026-11-05, ex. a vendor grid with too many words and colours.
  Phrases that work in a cell: "no company name or address", "USPS, plain mailers", "in-house NMR and HPLC only".
- **A count repeated as words becomes marks** (Numbers). Loop essay, 2026-11-19, ex. the loop count said once, then
  bars showing 1, 2 or 3, with axis labels.
- **A split names each share on its segment** (Text). An art piece, 2026-10-26, ex. numbers not clearly tied to who
  they belong to; the bar became "artist 60% $9,400 | an art piece 40% $6,266".
- **One phrase lit per headline** (Text). The a drug-mechanism deck's habit, taken into a pitch deck on 2026-10-25: "Does my
  control *look like yours*?", "Six questions, six tools. *Use all of them.*"
- **An icon carries only words it renders** (Icons). A DJ studio header, 2026-10-24, ex. a wordmark too small inside
  its icon, made bigger instead of overlaid on waveforms.

## P5. Nearness and alignment claim relation

- **Group by what the reader does with it** (Composition). A DJ tool, 2026-11-06, ex. tags moved beside the set
  description, since both are copied. A public-health dashboard, 2026-11-08: a drawing became a thumbnail flush against
  its name.
- **Every line belongs to something** (Composition). A pitch deck, 2026-10-15 to 10-20, ex. floating text anchored.
- **Comparable items are rows** (Composition). 2026-11-05 and 11-06, ex. cards replaced by rows in an interactive
  table.
- **Air between, tight inside** (Composition). A pitch deck's one-pager, 2026-11-01, ex. a dense page given more
  negative space between elements and less inside them, and a disjointed timeline.
- **Shared alignment claims a relation** (Composition). Same one-pager: "elements arranged similarly should relate ...
  do not align in shared grid".
- **Vary the organisation, give it a centre** (Composition). A peptide explainer masthead, 2026-11-05, ex. a row
  rearranged as a diamond around a central connecting element, for varied organisation and eye flow.
- **Connect related elements with lines** (Composition). An art piece's ring, 2026-10-26, ex. an icon joined to its
  line and drawn larger. A pitch deck, 09's timeline dots carry 1 to 4 and drop to their cards; 05b's batch in the drop
  zone has a dashed leader to its dot on the map.

## P6. Few measures, held exactly

- **Uneven cards on one row grid** (Gotchas). A pitch deck, A4, 2026-11-09, ex. a large block of cold white; the cards
  went onto one subgrid and were tinted, green for what is shared, pink for what stays yours, a pitch deck on white
  between them.
- **One left edge, two measures, one rhythm** (Composition). A DJ tool's about page, 2026-11-06, and a peptide
  explainer, 2026-11-05, ex. inconsistent margins and an indented legend; left edges at 200, 220, 320 and 960 became
  220. Same page: 640 px prose centred in 880 px figures still read uneven, since the keys' rules spanned 880 while
  their swatches began at 640, four vertical edges.
- **A row fills its rows** (Composition). An MoA explainer, 2026-11-17: four identity entries fell to 3 + 1, because
  four 180 px columns plus three 32 px gaps did not fit a 740 px band; one row of four, or 2 × 2. A peptide explainer
  BPC-157 property cards, 3 + 1, 2026-11-20, ex. an overhanging cell made a 2 × 2 matrix. Counts no grid divides: 13
  drawer cards, 19 glossary terms.
- **Balance in every view** (Composition). A pitch deck, 02a and 02c, 2026-10-25, ex. awkward negative space after half
  the words moved to the PDF. A DJ tool header, 2026-10-27: title, menus and links with matched centres looked off
  until baselines matched within a pixel.
- **Break lines at the sense** (Composition). A pitch deck's one-pager, 2026-11-01, ex. a sentence started on a new
  line or fit on one, after "Nobody / calibrates". Resume summary beside the contact list, 2026-11-08: line ends 351 to
  480 px became 404 to 443 with balance. A public-health dashboard, 2026-11-08, ex. a line fit to one to avoid an
  overhang. CV, 2026-11-09: the web container was 6.1 in against 7 in in print, so "AI" fell to its own line and a
  heading wrapped under the date column; "Coursework" went over "Undergraduate and graduate: Python, ...".
- **Type reads at a glance** (Composition). Loop essay, 2026-10-25: a dozen 11 px labels raised to 12 to meet text-size
  practice.
- **Hold a distance floor** (Colour). a peptide explainer, 2026-11-21: in light mode a hot pink became raspberry, since the
  hotter pink folded into the vermillion for tritan readers; the rule came with "measure only pairs that share a
  figure".
- **design_budget colour count** (Checkers). a peptide explainer, 2026-11-17: 29 hexes were 15 roles × 2 themes, so
  `--colours 30` was the honest line.
- **Prune, then prove** (Checkers). a peptide explainer, 2026-11-05: classes 43/40 became 26/40, 61 selectors dropped,
  1,703 elements identical. A comment naming "head.html" read as the class `.html` and killed rules; a control built
  minutes earlier was worthless while another session edited the shared head.

## P7. The real thing over an imitation

- **Three real examples beat a word list** (Text). A DJ tool's process page, 2026-10-27, ex. one table with three
  examples in real DJ words in place of a word list. A list of accepted words and a second table of history had read as
  clutter.
- **Generated prose reads its numbers** (Text). a DJ tool's about page, 2026-11-03, the worked transition on set C: "123 to
  123 bpm, a 0.0% jump" became "both at 123 bpm".
- **Warnings borrow safety signage** (Icons). A DJ tool's flags, 2026-10-26, ex. warning signs modelled on chemical and
  fire safety symbols, each linking to its definition.
- **Draw the palette from the work** (Colour). a DJ tool, 2026-11-03: one re-measure wrote the art's hot pink and cyan
  over the studio's rose and slate in the live studio, because a "keep the hand value if close" rule could not hold
  picks far from the art.
- **Measure the colour the browser paints** (Colour). a peptide explainer, 2026-11-21: a diagnosis from the spec, that deep
  shades drift purple, was wrong; Chrome kept the hue. A second measure of the merged palette found three tritan
  pairs under the floor that the search had passed.
- **A material obeys its physics** (Colour). A cover's lettering, 2026-11-04, ex. drips that first ignored physics,
  then read as slime; the drips live in `the type generator` drips().
- **A hero graphic gets three concepts** (Gotchas). A peptide explainer's masthead hook, 2026-11-17: one concept
  refined three times, with no versions tested against it.

## Work lands once (work-practice §6)

- **One doc, two media** (Composition). 2026-10-26, ex. the submission and the web page made one doc; an art doc prints
  as the 8-sheet submission, and the old Submission file only forwards to it.

- **Anything public is read at its rendered width** (Gotchas, P7). A README's file map wrapped on 11 of its 13 lines,
  worst 104 characters, so every second column folded under its first and "html-slide-deck" broke as "html-slide-" /
  "deck"; the same map in the agent-facing file wrapped on 21 lines, and a sample report on 5. Seven green checks had
  called the page fine, because none of them measured width. The fix was a check: `tests/formatting.py` flags an
  aligned line (two or more spaces between visible text) over 78 characters inside a fenced block, and leaves a plain
  long command alone, since a long curl has nothing to misalign. (2026-11-21, ex. public content checked for formatting
  failures before it ships.)

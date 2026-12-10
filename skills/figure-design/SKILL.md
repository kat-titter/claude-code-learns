---
name: figure-design
description: Designs figures that read at a glance - charts, plots, maps, timelines, diagrams and Mermaid flows, static or interactive - with labelled axes and units, a key outside the plot, nothing overlapping and one scale for spacing and size. Use when making or reviewing a figure, placing a legend, fixing overlapping labels or cramped panels, or drawing a flow diagram.
when_to_use: Before drawing any figure; when a legend covers data or does not say which mark is which; when a diagram's labels are unclear. Molecules, cells, micrographs and mechanisms go to science-figures.
---

# Figure design

A figure answers its question without the reader hunting: what is measured, which way is good, which mark is which.
Start from the defaults; depart from one only for a reason the figure itself shows. Drawing the science inside a
figure (molecules, proteins, cells, micrographs, mechanisms) is science-figures. Nine principles come first; every rule
below is a case of one, tagged P1 to P9, with a few words of where it came from. Long cases:
[references/cases.md](references/cases.md). The sections run in the order a figure is built: defaults (§1), keys,
titles and edges (§2), spacing and sizing (§3), many channels (§4), diagrams (§5).

## Principles

1. **Every axis and mark says what it is.** Quantity, unit, which way is good, what one mark stands for, n and error.
2. **Drawn true to scale.** Lengths, sums, dates and sizes at their real proportion; an enlargement states its factor.
3. **Label in place; the key shows only what is left.** Each entry drawn as its mark, a word long, below the plot.
4. **The data area holds only data, every element in clear space.** Reserve room first, then place; measure every frame.
5. **A figure is one block.** Drawing, key and caption share one edge and one width, and stay together on one page.
6. **One variable per channel.** Shape, size, colour and opacity each carry one measure; a mark's form means one thing.
7. **Compare on one shared scale.** Shared time on one x, variants stacked, measures merged before a panel is added.
8. **Titles state the finding; captions and hovers carry the rest.** The drawing itself carries labels only.
9. **In a diagram, nodes are things and edges are what happens.** Actors, tools and stores as nodes; actions on edges.

Where they come from, linked rather than copied: P1 is design-practice P3 ("of what?") on axes and marks, P2 Tufte's
lie factor (tufte-principles §2), P3 his words on the data (§6), P4 his erase (§3), P5 design-practice P5 (nearness)
for a figure's parts, P7 his small multiples (§5). Owned elsewhere: one meaning per colour (design-practice P2), one
type and spacing scale (design-practice P6), praised examples before a new form (work-practice P3), the
palette and fonts (the style skill).

## Gotchas

- **Overlapping categories stacked** (P2): when a source counts one event under several categories, they sum past the
  total; draw each as a line under the total, say once that one event counts under both, and give counts on hover
  (a public-health dashboard, 2026-11-08).
- **A data series with a darker outline** (P6): the fill alone carries the mark, no stroke (§3).
- **A value label that flips to the left of its mark** (P4) when space runs out: reserve a measured right margin (§3).
- **Keys of different kinds in one row** (P3), dots beside a shaded band: one row per kind of mark, each under its own
  minimal title ("fill", "left to right") with its keys below the title (§2).
- **A legend showing colour when lines differ by dash** (P3): draw each key exactly as its mark is drawn (§2).
- **An axis naming a quantity but not its meaning** (P1): say "1 = perfect agreement", or what each PC is, on the axis.
- **Mermaid defaults**, dark fills and every label on a node (P9): use lighter fills and put actions on edges (§5).
- **A label over a shape passes the legibility checker** (P4), which compares text with text: when the field's word
  must stay, move the drawing out of the label's lane, then look at the render.
- **Praised examples read by a web fetch** (work-practice P3): markdown loses every size, colour and margin; open each
  page in the browser pane and run one DOM probe plus a half-scale screenshot (a peptide explainer, 2026-11-05).
- **A padded caption box passes an edge check while its words stop short** (P5): measure the text's own line extents
  (a Range's client rects), never the element's box (a peptide explainer's v9).
- **A wider viewBox makes labels smaller** (design-practice P6): rendered px = authored size × block width ÷ viewBox
  width, so widen the block or raise the authored size (a peptide explainer, 2026-11-20).

## 1. Defaults

- **A new plot form starts from three praised examples of it** (work-practice P3): read how each labels, colours and
  annotates, with computed styles (font sizes of body, headings, captions and svg text; fills and strokes; column
  width; radii and shadows), then write one table of URL, what it does and the technique to adopt.
- **Every figure says what its marks are** (P1): what a dot is (one well, one plate mean), n per group, what the error
  bar shows (SD, SEM, 95% CI), in the caption or a line under the title. A scatter, map or dot chart names its unit of
  observation in the key ("· one plate ● lab centre") and what a larger or ringed mark stands for; a count in the
  headline equals the marks drawn, and a different kind of thing gets its own mark and key row (a pitch deck,
  2026-10-25; a drug-mechanism deck, 2026-10-27).
- **Axes with labels, always** (P1): a line, ticks on round numbers (1, 2 or 5 × 10ⁿ) with values, a label with its
  unit and which way is good ("agreement with first answers (1 = perfect)"). Learned axes (PCA, t-SNE, a map) get a
  small two-arrow indicator naming each direction and their top loadings in plain words, the full list on hover
  (a DJ tool, 2026-10-20). An axis title is true for every series on it, and a label beside a mark anchors to the marks it
  names (a pitch deck's slide 04b, 2026-10-25).
- **Every y axis names itself and says what one value means** (P1), on a talk slide and on each axis of a two-axis
  plot: a short bold title in its series' colour, a second line such as "1 = same as first batch"; placement follows
  the house style (a pitch deck's slide 04c, 2026-10-26).
- **Two units on one axis** (P1): the primary bold, right at the tick; the secondary small, one step further out; units
  named once in the legend; nothing clipped or cut with an ellipsis (a DJ tool, 2026-11-05).
- **A trend gets axes or words** (P1): a squiggle without axes, or numbers joined by arrows, reads as noise; name each
  number ("125 in · 135 peak · 130 out bpm") or draw a real figure with axes (a DJ tool, 2026-11-06).
- **Row and column labels sit outside the data region** (P3): one line per row, its label left of the cells and right-
  aligned to their edge, the column labels above; cut a cell to its gist with the detail on hover rather than wrap;
  narrow columns stand their labels upright. A heat map shades every step of its scale, low to high (a peptide explainer,
  2026-11-21; a DJ tool, 2026-11-05).
- **Every figure is keyed: in place first, then a legend below** (P3): name each part where it is drawn (stems on their
  rows, A and B at the line's end, "switch" on the axis); what cannot be named in place goes in a legend band under the
  x-axis label, left-aligned with the plot, two rows at most, no explaining sentence. On the right only for a short,
  wide plot; two to four lines may be tagged at their ends. A key in the reader's notes alone does not count on a slide
  (a DJ tool, 2026-11-06; a pitch deck, 2026-10-26).
- **A key shows, it does not explain** (P3): each entry is the mark as drawn plus a word or two; meaning goes on the
  mark itself (ticks on a bar for its unit), and a key glyph stands for the class, so it carries no single item's
  label (a pitch deck's slide 04b, 2026-11-09). Unrendered or suggested items are empty rows of the same table, not cards.
- **A timeline is drawn to scale** (P2): time on a true axis, each event at its real date, year labels at boundaries,
  one segment per stint sized by its years with what was done there in a few words; labels under their marks or a row
  lower, leaders straight or with a real knee (a pitch deck's slide 02a, 2026-11-10; a DJ tool's process page, 2026-10-27).
- **Each mark and label in clear space** (P4): text apart from text and marks, marks apart from the key, labels off
  guide lines. Reserve room first (margins for tick labels, axis titles and the legend band), then place; nudging
  afterwards drifts. An animated figure is sized from the largest extent any frame reaches and swept frame by frame
  (a peptide explainer's hook, 2026-11-17). Measure with page-legibility-check at 1280 and 400 px, light and dark.
- **Every element on one size and spacing scale** (design-practice P6, §3).

How the defaults look in common tools:
```python
# matplotlib >= 3.7
fig, ax = plt.subplots(layout="constrained")
ax.set(xlabel="dose (µM)", ylabel="cells per well")
# the legend gets its own band below the plot
fig.legend(loc="outside lower center", ncols=3, frameon=False)
```
```python
# plotly
fig.update_layout(xaxis_title="dose (µM)", yaxis_title="cells per well", margin=dict(b=120),
                  legend=dict(orientation="h", x=0, xanchor="left", y=-0.22, yanchor="top"))
```
In SVG or D3, size `margin = {top, right, bottom, left}` for the labels and the legend band, draw the plot in one `<g>`
and the legend in its own `<g>` translated below it. Mermaid diagrams have no axes; edge labels carry the meaning (§5).

## 2. Keys, titles and edges

- **One row per kind of key** (P3): points, lines, shaded regions and glyphs each get their own row, in the figure's
  order, each drawn exactly as in the figure (shape, size, colour, opacity, line style) beside a short plain label. A
  text note ("dashed: activity") is not a key: draw the dash. Stack rows on a narrow pane; take each swatch's colour
  from its mark's token (an essay, 2026-10-25; a DJ tool, 2026-10-27).
- **One word per legend label** (P3): the mark's noun, singular ("vocal", "drop", "kick"); the rule behind it goes in
  the hover card (a DJ tool, 2026-11-06).
- **Every small figure keys itself** (P3): a one-line key under each repeated picture naming only the marks it draws; a
  shared key above a grid goes unread (a DJ tool's take cards, 2026-10-27).
- **The key lives with its figure** (P3): each figure, plot or table keys only the marks it draws, beside it; a
  page-wide strip of every mark before any figure means nothing yet (a peptide explainer, 2026-11-06).
- **Swatches sit whole inside their box** (P3), inset 1 to 2 px; a flat-based shape gets its baseline drawn; re-check a
  flagged spot at real size (a DJ tool, 2026-10-20).
- **Group key rows and space by group** (P3): what the marks encode, then their states, then guides; a small gap inside
  a group, a clearly larger one between (8 and 21 px). A vertical guide gets its own row, or it reads as a separator.
- **A legend of several rows is a grid** (P3): each row named in one column so every first key starts at one x, a gap
  between rows, rows in the order their marks stack above (a DJ tool, 2026-10-27).
- **Label lines directly when they share a plot** (P3): each tag right-aligned at the plot's edge, level with where its
  line starts and in that order, nudged apart; when tags toggle their lines, the tag is the key (a DJ tool, 2026-10-26).
- **The key sits below the illustration, outside the plot, and out of the caption prose** (P5): its own strip between
  drawing and caption, the hairline under the key so the key belongs to the picture (a peptide explainer, 2026-11-05).
- **A figure is one element on one page** (P5): drawing, key and caption stay together. When the unit does not fit,
  shrink the drawing only as far as its smallest label stays legible, then give it a page or spread of its own; a
  multi-panel figure taller than a page sets its panels side by side with the legend in a column beside them (a
  peptide explainer's book, 2026-11-29).
- **One clear edge per figure block** (P5): key and caption share a left edge and everything flows inward; the
  drawing's leftmost label starts on that edge and nothing clips on the right; caption and key run the figure's width
  while prose keeps its measure. Measure every figure each publish, and port a fix to sibling documents the same day
  (a peptide explainer, 2026-11-05 and 11-06).
- **A wrapped key fills its last row at least half** (design-practice P6): give the key the figure's full width, move a
  repeated noun into one group label, and at phone width use two even columns; count items per row, not pixels
  (a peptide explainer, 2026-11-05).
- **Figure and slide titles are the takeaway, in scientific prose** (P8): a declarative sentence naming the variable
  and its direction, supported by the figure ("Skin permeability of peptides falls with molecular mass"), never a
  question or a play on words; prose keeps its voice (a peptide explainer, 2026-11-20).
- **Panel titles are scientific noun phrases** (P8): "Formation of a peptide bond", one size and weight for every
  panel title and column head, text only where needed (a peptide explainer, 2026-11-21). Check a rewritten title against the
  heading above it, so the pair says two things, and against the drawing, so it names only what is drawn.
- **Bars carry no sentences beside them** (P8): the axis gives the value, a hover card the number, example, reason and
  source, with a static note for print; how a figure was made goes in the source line or nowhere (a peptide explainer,
  2026-11-21).
- **Arrows route around text** (P4): no arrow, leader or connector crosses a label or title; bend the path or move the
  words, with a few px of clearance; the figure lint checks it (a peptide explainer, 2026-11-21).
- **Text keeps clear space inside its box** (P4): at least one label height from the box edge; cut words or widen the
  box, keeping the gap (a peptide explainer, 2026-11-21).
- **A mark's shape says only what it means** (P6): an arrow between two lanes reads as motion from one to the other,
  so an event on one lane is a plain stick, flat, its glow on the edges (a DJ tool, 2026-10-27).
- **One colour per class, checked as a set** (design-practice P2): no other key entry wears a class's colour, the set
  is checked for distinguishable pairs on the surface the marks sit on, and past three classes a label carries what colour
  alone can't (a public-health dashboard, 2026-10-27).
- **A breakdown by category is its own figure** (P6): a pie or donut whose slices differ in colour and texture, its key
  giving each share and members; hovering one lights it wherever else it is drawn (a DJ tool, 2026-10-26).

## 3. Spacing and sizing

- **One type scale** (design-practice P6): title > axis label ≥ legend ≥ tick labels, nothing under 11 px as rendered
  on screen (7 pt in print). Check figure text as authored size × slot scale, and size the block to the type when a
  larger authored size would push labels off the drawing.
- **One drawing hand per page** (design-practice P6): each panel authored at a viewBox width that renders at scale 1 in
  its slot; shared arrow markers; two stroke weights (about 1.4 for rims and guides, 2.2 for arrows and data lines);
  one node style (2026-10-24).
- **Margins hold what sits outside the plot** (P4): the plot-to-legend gap is about one tick-label height; tick steps
  clear their labels (`step × pitch ≥ 1.5 em + 2 px`).
- **Marks fit their density** (P4): points shrink as the count grows and at phone width; guide lines break around marks
  and labels.
- **Value labels sit on one side of their marks, right by default, in every row and figure** (P4). Reserve the margin
  by measuring the widest label (canvas `measureText`) rather than flipping a crowded label to the left; row names
  right-align against the y axis so name, mark and value read as one line. A key entry sits beside the mark it names,
  aligned to the same edge, not in a strip that wraps onto a second row (ex. a resources page, 2026-12-02).
- **A log axis shows that it is one** (P1): minor ticks at 2 to 9 in every decade so the squeeze is visible, and the
  axis title says "log scale, each gridline 10×".
- **Every figure names its winner and its control** (P8). The title states the comparison; the mark that wins is the
  one in colour; the standard it is judged against is drawn (the year before, the decade's range, the deadline line
  with the late zone hatched), so the reader never has to supply the baseline.
- **A data series carries no outline** (P6): bars, bins and areas are flat fills with no stroke. A darker border is a
  second mark that thickens thin marks and fights the fill; part neighbouring fills with a 2 px surface gap instead.
- **A bar's end on the axis is square** (P2). Rounding is the rare exception: a stacked bar (a share split, a
  pass/fail strip) may round its outer free ends while its segment dividers stay square, so it reads as one object
  cut into parts.
- **Figures share the reading column's left edge** (P5): keys, controls and captions left-align with the text; a solo
  panel fills the content width.
- **Captions name, figures speak** (P8): cut a caption to number and title when the figure and the sentence above
  already say the rest; keep clauses that carry an undrawn fact.

## 4. Many channels on one plot

- **One variable per channel** (P6): shape for a category; size, colour and opacity each for one measure, its good end
  big, bright and solid, both ends said in the key ("lower → rank 1"). Let the viewer pick a channel's measure when
  several compete.
- **A sequential ramp from the work's own tones** (P6), ordered by lightness, so it reads as its own scale; a symbol
  that means something elsewhere keeps its form.
- **Time as a shade, a state as an outline** (P6): points in time order run light to dark in one hue, one item keeping
  its shade in every panel; a flagged state is a ring in a colour the palette already has; the key draws the ramp as an
  arrow with its first and last dates (a pitch deck's slide 04c, 2026-10-26).
- **Options scored on several features are a ranked heatmap table** (P6): rank and score first, the sort named in the
  header ("fit ↓"); one square cell per feature with its value printed, the ink flipping with the fill; one sequential
  scale whose good end is the same in every column (a cost flipped so high is good), the key naming both ends; the
  current choice as a reference row on top; words on hover. Signed values take a diverging scale centred on 0, and
  features are correlated once across the options, since two that move together count one thing twice (a DJ tool,
  2026-11-03).
- **Views that share time share one x-scale and one left gutter** (P7), exact to a pixel at 0, a midpoint and the end.
- **Many measures as lines on one plot** (P7): the three that matter most on at first, ranked from the reader's own
  words where they gave any, the rest a chip away; the y axis of the line under the pointer appears in that line's
  colour and dash with its unit, other lines dimmed. Sort points by x before smoothing (a DJ tool, 2026-10-27).
- **Merge before adding a panel** (P7): two measures sharing an x axis go on one plot with a y axis each side in its
  line's colour; one threshold line serves every series it applies to (a pitch deck, 2026-10-26).
- **Variants that differ a little are drawn to be compared** (P7): stacked on one time axis, the same marks in the same
  order, the stretch where they differ marked, every bar and shade keyed (a DJ tool's take cards, 2026-10-27).
- **To show one measure predicts another, stack them on one time axis** (P7): cause on top, effect below, each joined
  in time order, the flagged span shaded across both; a scatter hides the order and the moment (a pitch deck's slide 04b,
  2026-10-25).
- **One scale per drawing, and every enlargement says by how much** (P2): bring each part of a mockup or elevation to
  one pixels-per-unit; an inset carries its measured factor ("× 4.6") beside the lines joining it to its source (an art piece
  sink mockup, 2026-10-26).
- **Nested units, drawn nested and to scale** (P2): a hierarchy (cell in well in plate in lab) as concentric rings in
  one unit, the count or spread at each level (a pitch deck's slide 04a, 2026-10-26).
- **A projection for the eye carries the measured verdict beside it** (P2): a 2-D map can place a point where it looks
  wrong, so draw the deciding numbers next to it as bars (a pitch deck's slide 04b).
- **Open on the view the reader cares about** (P8), a learned map one pick away; micrographs carry a scale bar with its
  true unit (controlled-comparisons).
- **A pie's labels sit beside their own slices** (P3): right-facing slices labelled right, left-facing left, rows
  balanced, each header level with its slice's middle; leaders level or out to a knee, never diagonal; a hovered slice
  pops in its own colour, pulled out a few px (a DJ tool's genre pie, 2026-10-27).

## 5. Diagrams and flows

- **In a flow diagram, nodes are things and edges are what happens** (P9): actors, tools, files and stores are nodes;
  actions, triggers, conditions and timing label the edges; close the loop back to the actor it serves. Name the real
  thing (`feedback-nudge.py`, not "feedback hook"), give a category one real example, and leave off a group title the
  edges already say (claude-code-learns README, 2026-10-25).
- **A person is drawn as a person** (P9), head and shoulders, where they act, so each human touch shows; when Mermaid
  cannot draw it, draw the SVG by hand (claude-code-learns, 2026-11-05).
- **When a process names several kinds of things, draw how they relate before the examples** (P9): one small diagram
  puts every kind in sequence with a distinct mark (solid, dashed, plain), each labelled with what made it; the same
  marks then sit on every example image, and a close-up's source region is boxed with its zoom. Images that illustrate
  points on a line sit above their points, labelled once on the line (a generative pipeline, 2026-10-25 and 10-26).
- **A second accent carries one meaning** (design-practice P2) everywhere it appears, named once in the key (loop
  table: lavender amplifies, amber brakes).

## Related

science-figures (molecules, cells, micrographs, mechanisms), tufte-principles (data-ink, lie factor, small multiples),
hci-principles (design rationale, affordances), page-legibility-check (measure overlaps, contrast and size),
design-practice (the page, colour), app-design (interaction), interactive-figures (figures that respond),
controlled-comparisons (fair scientific comparisons, scale bars), the style skill (taste).

## Provenance

Split from design-practice on 2026-10-25 when it passed 260 lines, with the legend, axis, channel and diagram guidance
moved here intact. Split again on 2026-11-21, when the molecule, cell, micrograph and mechanism guidance went to
science-figures and this skill kept the chart and diagram craft. The defaults in section 1 came the same day as the
first split, ex. axes and labels always shown, no overlaps, the legend outside the plot, spacing and sizing considered.
2026-12-01: restructured principle-first, nine principles with every rule tagged to one, long cases moved to
references/cases.md.

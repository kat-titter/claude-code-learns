---
name: science-figures
description: Draws the science itself in a figure - molecules and chemical structures, proteins and cells, micrographs, assay plots and mechanism-of-action diagrams - at one level of abstraction, with real icons, a hue per class rather than per instance, and a claim a specialist would accept. Use when a figure must show machinery rather than boxes, or when a scientific figure reads as a cartoon or a toy.
when_to_use: Before drawing a figure whose subject is a molecule, a cell or an experiment; before a micrograph panel or strip plot is published; when a mechanism is becoming a chain of boxes.
---

# Science figures

A scientific figure shows the thing, not a picture of the idea of the thing. The sections run in the order a figure
is built: the molecule (§1), the biology around it (§2), the colours that code them (§3), the mechanism that joins
them (§4), and what the experiment saw (§5). Nine principles come first; every rule below is a case of one, tagged P1
to P9, with a few words of where it came from. Long cases:
[references/cases.md](references/cases.md). Axes, keys, spacing and flow diagrams are figure-design; a fair
comparison, its controls and its scale bars are controlled-comparisons; a whole mechanism page is moa-explainer.

## Principles

1. **Show the thing itself.** Real structures and machinery with shape; a box only after a drawing of the step fails.
2. **One level of abstraction and one scale per figure.** Every element at one realism, true relative sizes.
3. **Drawn from the source.** Computed geometry, open icons with their licence, the pipeline's own intermediates.
4. **A thing's identity travels with its mark.** Glyph, name, structure and hue the same on every figure and page.
5. **A hue codes a class, and the page's subject decides the class.** Siblings share a family; context is grey.
6. **Two marks drawn alike claim two things alike.** Draw the real, citable difference, or draw one thing.
7. **A note sits on the part it describes.** On the residues, inside the protein, climbing from chemistry to function.
8. **The figure claims what a specialist would accept.** The mechanism, the verdict left to the prose; names drawn, definitions below.
9. **The field's published conventions.** Its layouts, its glyphs for DNA and membranes, Nature and Cell style.

Where they come from, linked rather than copied: P4 applies design-practice P2 (one thing, one form) and
design-practice P5 (nearness) to molecules, P5 is design-practice P2 for compounds, P3 is design-practice P7 (the real thing), P8 echoes
Tufte's "compared to what?" (tufte-principles §1). Owned elsewhere: axes and keys (figure-design), fair comparisons
and scale bars (controlled-comparisons), every number's source (citations), the palette (the style skill).

## Gotchas

- **A mechanism drawn as a chain of labelled boxes** (P1), Gαs → adenylyl cyclase → cAMP as rectangles: draw the
  machinery's shape and the drug's structure where it acts (§4).
- **An organ, instrument or protein drawn by hand when an open icon exists** (P3): take it from Health Icons (CC0),
  Bioicons or Servier Medical Art, note the source and licence, and draw only what no set has; look in the project's
  own icon folder first (§2; a peptide explainer, 2026-11-05 and 11-06).
- **A hue spent on each instance when the reader needs the category** (P5), four compounds in four colours: a hue codes
  a class (§3).
- **A caption that passes a verdict** (P8): state what the thing does, in one sentence a specialist would accept (§4).
- **A micrograph panel laid out by hand** (P9), ex. a bare "Masks" column or a scale bar with no unit: follow the
  published layout, which settles each of these (§5).
- **A detail card drawn over the glyph just clicked** (P4) hides the anchor it belongs to: open it clear of the glyph
  and its link (a peptide explainer, 2026-11-05).

## 1. Molecules and structures

- **A glyph that stands for a thing carries that glyph where the thing is drawn in full** (P4): put the figure's own
  glyph, same shape and colour, in a strip above the full structure, and give both one `data-k` inside a linked block
  so pointing at either lights the other; words alone do not join them (peptide doc 1, 2026-11-05).
- **A thing's identity travels with its symbol** (P4): formula, full name, structure and provenance sit beside the
  glyph they describe, not in a column across the figure; where the detail is too big, the glyph itself opens it as a
  card (a peptide explainer, 2026-11-05).
- **Draw a chemical skeleton from its real geometry, not by eye** (P3): compute the vertices and project them (adamantane
  is the diamond lattice: four CH at the odd-signed corners of a cube, six CH2 at the axis points); a short script
  emitting bond paths is faster and right. Past one molecule, a small generator: rings from a ring-from-vertex helper
  (ipso atom plus direction from the ring centre), fused rings from the shared edge, chains alternating ±30°, bonds
  trimmed at labelled atoms, and a non-bonded distance check before drawing (a peptide explainer, 2026-11-05).
- **Name the parts a reader should recognise** (P3), a peptide's residues or its acyl tail, with short labels placed by
  measured clearance from every atom and atom label, stepping in small increments with a cap, so a long label stays
  on the drawing.
- **Where a compound's identity rests only on vendor synonyms, draw nothing** (P8) (PubChem depositor names, no ChEMBL
  synonym) and say on the figure why; an invented structure is worse than none.
- **A note sits on the part it describes** (P7): a residue, domain or region note is a bracket or tick under those
  residues with a short label, not a grid of cards beside it; a note about the whole molecule spans its length
  (a peptide explainer's MOTS-c, 2026-11-21).
- **Hover a region, not a residue, and climb from chemistry to function** (P7): the hover on a stretch of chain lights
  it and says what the residues are, what they make the peptide do and what that does for the cell, with the source.
  Brackets hug their residues between the bead row and the chain; hovering any bead, name, atom or bracket lights that
  residue in every view and says in one line whether it matters for function, or "no known role" (a peptide explainer
  BPC-157 and MOTS-c, 2026-11-21).

## 2. Drawing the biology

- **One level of abstraction per figure** (P2): every element in a panel at the same realism; a cartoon enzyme beside a
  full skeletal formula reads as a toy. Pick the register (surface silhouettes traced from real structures,
  BioRender-style) and draw every protein and drug in it, true relative size on one scale, a magnified inset labelled
  with its factor (a peptide explainer's Figure 2, 2026-11-20).
- **Molecular machinery from real assets** (P1, P3): enzymes, receptors in a bilayer and antibodies from Bioicons or
  Servier, the drug as its real structure; circles and boxes read as a diagram, not biology (a peptide explainer's Figure 2,
  2026-11-06).
- **Draw in the field's own conventions, with depth** (P9): for cell biology, DNA as a helix with the gene banded and a
  bent promoter arrow, membranes as bilayers, proteins with shape, modifications as small lettered circles, soft
  shading, the math written where it belongs (2026-10-24).
- **A mechanism shows shape at every step** (P1): the drug as its structure (or bead string) at its site, the receptor
  in its bilayer, enzymes and transporters as proteins with a pocket, second messengers as small molecules, vesicles
  fusing, DNA bound at its element (a peptide explainer's port, 2026-11-05).
- **When the question is how things differ, draw the things** (P1): a key in a pocket, a chain along a groove, a hand on
  a face, each with the measured quantity as a small bar beneath, rather than labelled blobs on axes (a peptide explainer,
  2026-11-05).
- **The drawing names; the legend explains** (P8): a label is the thing's name ("cytoplasm"), its definition goes in
  the figure legend; explanatory phrases inside the drawing make it a diagram (a chemistry explainer, 2026-11-06).
- **In systems cell-biology figures the protein's label goes inside its shape** (P7): subunits, kinases and enzymes
  carry their short name centred in a glyph sized to hold it, which also ties an enzyme to its gene bar; text crossing
  a stroke needs a paper halo (`paint-order:stroke`) (a peptide explainer, 2026-11-05).
- **A real icon for an organ or object** (P3): a CC0 outline (Health Icons, healthicons.org) filled with a flat token
  colour, source and licence recorded in the repo; the outline variant on a line-art page, since filled glyphs sit
  heavier than the drawings. Define each icon once as a `<symbol>` and place it with `<use>` (a chemistry explainer,
  2026-11-06).
- **Two marks drawn alike are a claim that the two things are alike** (P6): inside one comparison, the glyph carries the
  real, citable difference or you draw one thing (one receptor with a question mark and two labelled claims, a
  peptide explainer, 2026-11-05). A glyph recurring across figures for different instances is fine when the key names the class
  ("class A GPCR, seven helices").

## 3. Colour for compounds and classes

- **The page's subject decides what a hue codes** (P5): on a page about a cell, hues code places in it; on a page about
  a set of compounds, each compound is the category and gets its own hue. Decide from the page's subject, not the
  library-wide code, and draw the hues from the existing token set (a peptide explainer, 2026-11-05).
- **Classes sit on one axis at one level** (P5): group by one kind of property (body function, origin or site of
  action), every class named with the same kind of word ("appetite / energy / mind / repair") (a peptide explainer,
  2026-11-21).
- **A hue codes a category, not an instance** (P5): four compounds at plasma-membrane receptors share one hue ("same
  target class, different molecule"); check every mark against the code, since one acting in the nucleus had been
  wearing the receptor hue (a peptide explainer, 2026-11-05).
- **Siblings in one class share a hue family, never one hue** (P5): two members get two clearly distinct strengths of
  the class hue everywhere they appear, and the key names the molecules, not the axis's measure (a peptide explainer
  Figure 7, 2026-11-21).
- **A subject and its endogenous counterpart share a hue at two strengths** (P5): the drug saturated, its natural ligand
  the same hue at about 22% with a stroke, so "same binding site" survives while the subject stays where the eye lands.
- **A compound keeps its hue in every figure** (P4): figure, key, chip, table dot and hover; grey is for shared
  machinery and context, never a named compound (a peptide explainer's GHK-Cu, 2026-11-21).
- **One thing, one colour, wherever it appears** (P4): a compound drawn rose at its receptor gets a rose bar in the
  results below; where an identity code and an evidence code collide, identity wins the hue and the evidence goes in
  the heading or caption. A bar labelled where it sits needs no key row (a peptide explainer, 2026-11-05).
- **An entity on two pages keeps its colour and name on both** (P4): that shared hue is what a reader uses to carry an
  idea between them; say the link in the caption and tell the other page's session which token you used (a peptide explainer,
  2026-11-05).

## 4. Mechanisms

- **Position makes a biological claim.** For each actor, show what it is, where it acts, what it does and what
  changes as a result. Test this with the caption hidden. Trace every arrow from its source to its target and
  say the verb aloud. Use the spatial and causal checks in `references/moa-figures.md` before publishing.

- **A figure's one-line claim states the mechanism, not a verdict on it** (P8): the current understanding of what the
  thing does, in one sentence a specialist would accept ("Aticaprant antagonises the kappa-opioid receptor on dopamine
  terminals, removing dynorphin's Gi/o-mediated inhibition of dopamine release"). The surprise belongs in the prose;
  evidence status ("terminated for insufficient efficacy") is a fact and stays (a peptide explainer, 2026-11-05).
- **A drug's mechanism of action has a playbook** (P1, P8): `references/moa-figures.md`, the five things the figure
  carries, what to draw per target class (GPCR, enzyme, transporter, channel, nuclear receptor, biologic), the evidence
  tier and the dashed arrow for an inferred step, the open question and date, and the scope (mechanism, not use).
- **Praised examples sit in `references/exemplars.md`** (work-practice P3): finished science pieces read in the
  original, each split into what to adopt and what not to copy; read it before a new kind of figure or booklet, and add
  each new example the same way.
- **A mechanism gets a deep figure: parts, circuit, signal** (P1): three panes under one plate, each with a small header
  and live readout; flux as dots moving along each reaction at the model's speed; the abstract circuit; the signal on
  a strip chart with the real parameter on one slider; a chain row reading shape → pattern → function.

## 5. Micrographs and assay plots

- **Micrograph panels follow the published immunocytochemistry layout** (P9): one column per channel plus "Merge";
  each channel label below its column, in that channel's display colour and regular weight, the stain name alone
  ("Hoechst", "Phalloidin + WGA"); a masks column names object and method ("Nuclear masks, Otsu + watershed") and the
  caption says what made them; single channels in greyscale; condition labels at the left of each row; nothing above
  the images but the panel letters, and no bold but the letters (Cell Painting figure, 2026-11-08).
- **Scale bars by the journal convention** (P9): a plain white bar inside a bottom corner, its length in small white
  text right above it ("20 µm"); a house style may fix the corner and whether the caption repeats it.
- **A condition needs no colour of its own** (P9): treated in ink, controls in grey, so colour belongs to the channels;
  an accented condition never reuses a channel colour.
- **Nature and Cell conventions** (P9): figure title under eight words, panel title under four, design details (wells,
  fields) in the caption; bold lowercase panel letters top-left; one sans at two sizes; axis labels with units; no
  gridlines; summary numbers (a ratio, a fold change) in the legend or on an axis, never a free text block (2026-11-08).
- **Spacing is measured** (P9): one constant gap between neighbouring panels, a larger constant between groups, one
  title-to-image gap above every column, a plot the height of the image block beside it; print the gaps from the code
  (2026-11-08).
- **A value over marks or a reference line gets a white backing pill** (P9), alpha about 0.7 and no edge, moved off the
  line and outside the point cloud (2026-11-08).
- **Points alone look barren; give each group a shape** (P9): one point per item with a half violin or thin histogram
  behind each group in its colour at low opacity, so the distribution reads while every point stays countable
  (2026-11-08).
- **A condition's colour travels across panels** (P4): its accent marks its points, its median value and its row or
  column label in the image panels alike (2026-11-08).
- **A method figure shows one real crop at every step, from the code that makes the result** (P3): one row per route,
  one panel per step, the number each step sets in its title (the threshold, the seed count, the objects in the crop);
  a comparison row says it is one; export the pipeline's intermediates, since a re-implementation drifts (a
  segmentation take-home, 2026-11-08).

## Related

figure-design (axes, keys, spacing, flow diagrams), tufte-principles (data-ink, lie factor), hci-principles (design
rationale), moa-explainer (the whole mechanism page, which reads `references/moa-figures.md`), controlled-comparisons
(fair comparisons, named controls, true scale bars), design-practice (the page around the figure),
page-legibility-check (measure overlaps, contrast and size), citations (every number's source), the style
skill (palette, type, strip plots).

## Provenance

Split from figure-design on 2026-11-21, when that skill passed 420 lines and was answering two questions at once: how a
chart reads, and how the science inside it is drawn. The cases are unchanged, from a peptide explainer and a chemistry
explainer (2026-11-05 to 2026-11-21), a Cell Painting figure (2026-11-08) and a cell-biology diagram (2026-10-24).
Mirrors the split published in claude-code-learns the same day. 2026-12-01: restructured principle-first, nine
principles with every rule tagged to one, long cases moved to references/cases.md.

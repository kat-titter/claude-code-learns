# Science figures: the cases

The long form of each case in SKILL.md, grouped by the principle it shows, with the words it came from. SKILL.md keeps
the rule and a few words of each case; read this when a rule needs its full story, or when filing a new case
(capture-lesson §2: most new cases fold under one of these principles). The finished pieces worth copying are in
`exemplars.md`, the mechanism playbook in `moa-figures.md`.

## P1. Show the thing, not the idea of it

- **Machinery, not boxes** (Gotchas, §2). A peptide explainer's port, 2026-11-05, ex. a mechanism shown with real
  shape: chemical structure and cell machinery. A cell-biology diagram, 2026-10-24, ex. rich scientific detail in place
  of an oversimplified sketch.
- **Real biology from existing assets** (Gotchas, §2). A peptide explainer's Figure 2, 2026-11-06: circles and boxes
  read as a diagram, ex. BioRender-style biological symbols from existing assets.
- **Draw the things that differ** (§2). A peptide explainer, 2026-11-05: after an abstract mass-vs-contact-area plot,
  ex. the pockets a small molecule, a peptide and an antibody bind, drawn.

## P2. One level of abstraction and one scale per figure

- **Same realism for every element** (§2). A peptide explainer's Figure 2, 2026-11-20: a cartoon enzyme beside a full skeletal
  formula and a near-realistic antibody: "a bit toy, more faithful biology, more like biorender, same level of
  abstraction for all elements".

## P3. Drawn from the source

- **Open icons over freehand** (Gotchas, §2). A peptide explainer's fig13, 2026-11-05, ex. a self-drawn brain replaced
  by an open-source icon; the icon was already in the project's own icon folder.
- **Outline icons on line art** (§2). A chemistry explainer Figure 9, 2026-11-06: filled Health Icons swapped for the outline
  set after the render; the blood drop, used in both routes, drawn once as a `<symbol>`.
- **A skeleton from its geometry** (§1). A peptide explainer, 2026-11-05: the non-bonded distance check caught an indole
  folded over its own peptide chain at 2.7 px (one bond angle fixed it); an uncapped label search walked a long label
  off the drawing, and a first guess landed on a carbonyl oxygen.
- **A method figure from the pipeline's code** (§5). A segmentation take-home's `steps.py`, 2026-11-08, ex. a
  step-by-step method figure: an example nucleus crop at each step, showing how the image changes.

## P4. A thing's identity travels with its mark

- **The glyph appears twice** (§1). peptide doc 1, 2026-11-05: a rose hexagon in a mechanism figure and a skeletal
  structure a screen earlier: "nothing connecting chem structure to pink hexagon, not clear theyre the sae hting".
  The fix: the glyph in a strip above the full drawing ("the rose hexagon in Figure 3 is this molecule") and one
  shared `data-k` in a linked block.
- **Detail beside the glyph** (§1). A peptide explainer, 2026-11-05, ex. structure and formula kept beside the
  molecule's symbol, perhaps as a pop-up. A card drawn over the mark just clicked hid the anchor it belonged to.
- **One hue in every figure** (§3). A peptide explainer's GHK-Cu figure, 2026-11-21: a peptide drawn grey in one figure
  while its others were reddish pink, ex. colour and visual language kept consistent.
- **One entity, two pages** (§3). A peptide explainer, 2026-11-05: one compound in both a small-molecule set and the
  peptide explainer, ex. used on both pages in the same colour, connecting the information.
- **Identity wins the hue** (§3). A peptide explainer, 2026-11-05, ex. a molecule and its effect bar below in the same
  colour.
- **A condition's colour across panels** (§5). Cell Painting figure, 2026-11-08, ex. a row's text recoloured to connect
  it to its condition.

## P5. A hue codes a class, and the page's subject decides the class

- **Classes on one axis** (§3). A peptide explainer, 2026-11-21: "GLP-1 drugs / mitochondria and brain / repair and skin"
  mixed a drug class, an organelle with an organ, and a process with an organ: "keep these all in the same degree of
  abstraction ... could better class organizations be made?"; picked by body function: appetite / energy / mind /
  repair.
- **The subject decides** (§3). A peptide explainer, 2026-11-05: Claude argued four compounds should share one
  site-of-action hue; then, ex. the four-molecule page gives each molecule its own colour, and the peptide page gives
  each peptide its own.
- **A class, not an instance** (§3). A peptide explainer, 2026-11-05, ex. whether different molecules get different
  colours: three compounds acted at plasma-membrane receptors and shared the receptor hue; the fourth acted in the
  nucleus and was wearing the receptor hue, so it moved to the nucleus hue. The question was answered by the code's own
  logic, then every mark was checked against it.
- **Siblings, a hue family** (§3). A peptide explainer's Figure 7, 2026-11-21: one rose marked both semaglutide and
  tirzepatide and was keyed "2025 sales", so one pink meant several things.

## P6. Two marks drawn alike claim two things alike

- **Same bundle, two subtypes** (§2). A peptide explainer, 2026-11-05: a panel contrasting two receptor subtypes drew both as
  the same seven-helix bundle: "what makes these different? showing same symbol for both". Only the receptor's name
  was in dispute, so it became one bundle with a question mark and the two claims as labelled arrows.

## P7. A note sits on the part it describes

- **Brackets on the residues** (§1). A peptide explainer's MOTS-c residue notes, 2026-11-21, ex. spatial positions that
  show meaning: each section bracketed on the peptide.
- **Hover a region, chemistry to function** (§1). A peptide explainer's BPC-157 Figure 10A, 2026-11-21, ex. notes
  placed close to the peptide, clear about which residue, and whether it matters for function. MOTS-c, the same day,
  ex. hover over a section rather than single amino acids, describing that subchain from biochemistry to structure to
  function. A legend line such as "grey: the backbone every residue shares" went.
- **Labels inside the protein** (§2). A peptide explainer, 2026-11-05, ex. labels placed in the shapes, as systems
  cell-biology figures do.

## P8. The figure claims what a specialist would accept

- **Mechanism, not verdict** (§4). A peptide explainer, 2026-11-05: "Occupying the receptor is not the same as treating the
  illness" became "Aticaprant antagonises the kappa-opioid receptor on dopamine terminals, removing dynorphin's
  Gi/o-mediated inhibition of dopamine release": "figures: objective, not opinion ... just describe 1 line takeaway of
  current understanding of MoA".
- **Names in the drawing, definitions in the legend** (§2). A chemistry explainer, 2026-11-06, ex. the drawing names
  cytoplasm and the figure legend defines it.

## P9. The field's published conventions

- **The immunocytochemistry layout** (§5). Cell Painting figure, 2026-11-08, four rounds of notes, ex. the legend
  below, published ICC figures as the model, no colour reused across meanings (AMG in black, since pink was the
  image's), units on the scale bar with "20 µm" above it, plain column labels, short titles, Nature and Cell
  conventions, Hoechst in blue with no parenthesis, masks named by object and model, a ratio block moved into the
  legend, consistent title spacing and panel balance, and median labels made readable on a white background.
- **Points need a shape** (§5). A strip plot of 1,000 nuclei, 2026-11-08, ex. a barren strip plot given a distribution
  shape, a violin or histogram.

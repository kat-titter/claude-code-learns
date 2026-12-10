# App design: the cases

The long form of each case in SKILL.md, grouped by the principle it shows, with the words it came from. SKILL.md keeps
the rule and a few words of each case; read this when a rule needs its full story, or when filing a new case
(capture-lesson §2: most new cases fold under one of these principles).

## P1. The first screen is the work, in the order it is used

- **Main actions first** (§1). A DJ tool, 2026-10-27, ex. a first screen built around playing the set, diving into
  transitions and seeing render progress.
- **Nested menus** (§1). Same day: "show user, set, version more clearly (nested drop down)".
- **Stack by importance** (§1). A DJ tool, 2026-10-27, ex. a transitions tool ordered tempo, then vocals, then metrics
  below the set; columns from most to least important, each toggleable; the full page width used.
- **A workspace shows the work** (§1). A DJ tool, 2026-10-26, ex. process content moved out of the studio, which is the
  workspace. 2026-10-27, on the about page, ex. kept separate from the studio but in its style and concepts.

## P2. The control invites the action; no sentence explains it

- **Whatever responds looks like it does** (§2). A DJ tool, 2026-10-26, ex. the way into a transition was
  undiscoverable; a quiet text line between rows was not found. 2026-10-27, ex. shaded buttons with slight depth
  throughout, drop-down arrows included, and tags styled almost like buttons.
- **The marks themselves are the way in** (§2). A DJ tool, 2026-10-27, ex. a transition's own circle opens its renders
  in place of separate legend buttons, and a count already shown elsewhere went.
- **Let the real control show itself** (§2). An art doc, 2026-10-26, ex. an instruction that told rather than showed,
  and line and bubble icons that did not help. The 2 minutes of a loop became a dot that runs the ring in two real
  minutes, "2 min" written only at its centre.
- **Show rather than tell** (§2). A DJ tool, 2026-10-27, ex. an instruction to press or drag removed, the interaction
  made obvious by design.
- **A hover state promises a response** (§2). A compound explainer's property cards, 2026-11-20, ex. a hover highlight
  on something not interactive. A matrix and a vial drawer had both control and target hovers; only the site pills kept
  one.

## P3. A control takes the shape of its job and sits on its object

- **Class honesty** (§2). an essay's Figure 1, 2026-11-19: a line-to-loop slider in an essay whose point is
  that closing is all or nothing. "line> loop is portrayed as continuous, should be discrete switch"; "class honesty.
  use discrete where discrete, continuous where continuous". A slider over a two-state choice claims states that do
  not exist, and a stepper over a real continuum hides them.
- **An action sits on its object** (§2). A DJ studio, 2026-11-06, ex. the set's export moved into the set's space, and
  the guide marked by a small sparkle button at top right.
- **A live tool steers by choice** (§2). A DJ tool, 2026-10-27, ex. hands-on choices in place of words, since speaking
  is hard while DJing live. Named choices: "ease B in", "ride the tempo up", "hit harder on the drop".
- **A label is its own control** (§2). A DJ tool's tracks table, 2026-10-27, ex. column toggle buttons redundant with
  the column labels, and "more" in place of "put away", kept positive.
- **One action for the selected row** (§2). A DJ tool's swap list, 2026-11-03: eight identical 'swap in' pills
  consolidated into one.

## P4. The frame holds still

- **Freeze the axis** (§1). a DJ studio, 2026-11-06: "I should always be able to orient myself in this x-axis space
  ... lock it at the top ... like how Excel will lock a row at the top".
- **A fold moves nothing above it** (§1). A DJ tool's checks fold, 2026-11-06, ex. opening the fold shifted the
  content's position.
- **One width, one shape through states** (§1). A DJ studio, 2026-11-16, ex. a transition window that narrowed while
  renders were in progress, kept one width. Row cells: number, disc, name, buttons, a lane the picture's size, time.
- **One header across pages** (§1). A DJ studio's two pages, 2026-11-06, ex. the header jumped when switching to about.
- **Selection controls stay in place** (§2). A DJ tool's map gate, 2026-10-27, ex. the lasso on by default to stop the
  layout jumping; the include/exclude row had appeared only on a selection.
- **State classes named apart** (Gotchas). a DJ tool: left-out rows were `tr.drop`, and the stylesheet's `.drop` (the
  file drop box) centred, padded and dashed them; 2026-11-16, a new row called `tk-new` wore the new-take flash's
  outline.

## P5. A hover answers one question, short

- **What is under the pointer** (§3). A DJ tool, 2026-10-27, ex. a long string of hover text cut to a short name of
  what is hovered.
- **A measure's card** (§3). Same day: "love the hover metric blurbs!"; then "i dont understand graphs? is this summary
  of this metric for this set?", which titled the figure in words. A key's card: "one long line hard to read, use
  symbol and brief text descriptors".
- **Label column in ch** (§3). A 4.6em column let "conversation" run into its bar; 12 characters became 12.5ch.

## P6. The system answers at once and never goes quiet

- **Anything that waits shows it is alive** (§4, Gotchas). A DJ tool, 2026-10-27: 4 to 7 s of empty skeletons, ex.
  spinners with no progress that then failed; cards now appear greyed out with load progress.
- **Glow means live** (§4). A DJ tool, 2026-10-27, ex. glow kept for what is live, a soft pulse in place of a dot that
  read as a transition, the kept take no larger than the others, and a lighter border on the pink highlight.
  2026-11-03, ex. in-the-mix pink had collided with keep pink; the in-the-mix glow went from rose to slate, and rose
  stayed the Keep's.
- **What is playing** (§4). A DJ tool, 2026-10-27, ex. no visible play bar for the version in the mix; the table row
  became the player, with its pink fill and no extra dot.

## P7. The person keeps control

- **What the person asked for stays in view** (§2, Gotchas). a DJ tool: the full-track take the person asked for was
  folded away for departing from a guideline, and they asked to see it.
- **A verdict can be taken back** (§4). A DJ tool, 2026-11-03, ex. a keep that can be unselected, from pink back to
  open blue.
- **Stop means now; a queue takes any number** (§4). A DJ tool, 2026-10-27, ex. a real pause/stop symbol and behaviour
  in place of "stop after this one". 2026-11-03, ex. an unlimited render queue that can be cleared; a second press on a
  queued transition had added nothing.
- **Something generated can be made again** (§4). A DJ tool, 2026-10-27, ex. the number of tags and takes adjustable,
  and regeneration on demand. Tags after a song swap, 2026-11-03: a limit and default of 30, copyable, regenerated as
  songs swap.

## P8. Borrow the conventions people already know

- **A toggle's icon is drawn** (§4). A DJ tool, 2026-10-27: the row's ★ fell back to another font and read as an
  asterisk.
- **An action is its symbol** (§2). Copy to clipboard and export to SoundCloud looked alike and stayed two buttons, the
  export wearing the service's mark.

## design-practice principles, applied to apps

- **Controls in one group are siblings** (P2 there; §2). A DJ tool, 2026-10-27, ex. one set with a shaded region its
  siblings lacked, and two button classes for one role; an ordered class became one gradient dot, not three dots and "1
  to 13".
- **A control with nothing to choose goes** (P1 there; §2). A versions menu holding one version: "no user interaction,
  element not necessary".
- **An interaction's note beside it** (P5 there; §2). an art doc, 2026-10-26: the handle's note next to the handle, the
  water's note under the live water, rather than in a strip below; an icon at the start of each headline line beat a
  detached key row ("this is a little unclear").
- **Two controls, two names** (P2 there; §2). The faucet handle (the power symbol, rests the GPU while held) and the
  wall's power strip (turns the piece off): "behavior of switch on wall vs sink?".
- **Linked highlights, position and order** (P5 there; §3). A DJ tool, 2026-10-26, ex. position and order of elements
  connected better.
- **One number per item** (P2 there; §3). A DJ tool, 2026-10-27, ex. rendered takes hard to find on the cue map, given
  numbers in order of creation in place of letters.
- **A pop-up of what opened it** (P5 there; §3). Same day: "should show popping out of red check"; "simplify take
  preview ... this is in expanded view only".
- **One code per state** (P2 there; §4). A DJ tool, 2026-10-27, ex. pink for keep and blue for being worked on,
  everywhere, with a third symbol for rendering: a light-grey dotted ring that fills.
- **The mark alone says a row's state** (P2 there; §4). "excluded songs should always be left-aligned, no
  strikthrough".
- **One table per kind** (P2 there; §4). A DJ tool, 2026-10-27: the Recommended table folded into the tracks table, ex.
  one table for songs with every class, the same dot and style as the playlist, one row height, and one format for
  positions (a recommended place "#02" as the set's "#01", not "after 01").
- **No build stamps** (P1 there; §4). "dont show updated text".

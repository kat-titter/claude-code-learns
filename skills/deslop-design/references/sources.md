# De-slop design: sources and a starting ban-list

Read when you want the evidence behind a tell, or a ban-list to hand a model. Retrieved 2026-12-01; the discourse is
mostly practitioner blogs and one audit skill, so most of it is opinion with a checkable core. Where a claim is a stat
or an origin story, it is marked unverified unless a primary source backed it.

## The discourse

- **`avoid-ai-design`** - a Claude Code skill that audits and rewrites AI-generated frontend, calling itself "the
  design counterpart to `avoid-ai-writing`". Holds an 81-tell catalogue (`references/ai-tells-catalog.md`: a signal, a
  fix for HTML/CSS and for React+Tailwind+shadcn, and a source per tell), a zero-dependency scanner
  (`scripts/detect.mjs`: rule IDs, severity P0/P1/P2 by who notices, 6+ tells in one file flags it as a template,
  exit 2 as a CI gate, `avoid-ai-design-ignore` comments), and a silhouette test. Its own framing: a tell is "evidence
  of a default nobody chose, never proof that a model made the page." https://github.com/funboy322/avoid-ai-design
  Checkable: the scanner's class/string rules and exit codes. Unverified: its "57 of 120 pages carried 6+" count and
  the demo before/after.
- **`avoid-ai-writing`** - the paired prose-tells repo (the copy counterpart). https://github.com/conorbronsdon/avoid-ai-writing
- **"How to make your website not look AI-generated: 9 tells from Slopstrap's CSS"** (Alan West, dev.to, Nov 2026) -
  annotates Slopstrap, a parody framework of AI-look defaults. The nine: gradient hero text; indigo/violet accents
  (`#6366f1`, `#8b5cf6`, `#a855f7`); dark void with glowing orbs and a 48px grid; glassmorphism (`backdrop-filter:
  blur(16px)`); emoji-as-icons and the sparkle; `rounded-2xl` plus bento; one italic serif word in a sans headline;
  fat 4px coloured left borders; fake proof (pulsing dot, eyebrow pill, unsourced counters, logo marquee, invented
  testimonials). Fixes include a Tailwind v4 `@theme` reset so the build enforces the palette, one 6px radius, one
  heading and one body face. https://dev.to/alanwest/how-to-make-your-website-not-look-ai-generated-9-tells-from-slopstraps-css-3a73
  Checkable: the hexes and class names against Slopstrap's CSS; `@theme` behaviour. Unverified: the Tailwind indigo-500
  origin story (the author says it is "plausible, but nobody has proven it") and Slopstrap's traffic claims.
- **"Why do AI-generated websites all look the same?"** (Joshua Snoddy, Jul 2026) - violet-to-indigo, Inter, glass
  cards, centred-everything (hero, subhead, one button, three feature cards), shadcn `rounded-2xl`, emoji/lookalike
  icons; the squint test. https://www.joshuasnoddy.com/blog/why-ai-websites-look-the-same/ Mostly opinion; the tells
  are checkable as visible features.
- **The "why every AI site looks the same" genre** attributes the sameness to training data and untouched shadcn/Tailwind
  defaults. https://prg.sh/ramblings/Why-Your-AI-Keeps-Building-the-Same-Purple-Gradient-Website ;
  https://axe-web.com/insights/ai-website-design-sameness/ Secondhand on the Tailwind origin; treat as context.

## Copy tells: the em-dash is a weak signal

The em-dash alone does not mark AI text - good writers use it, and the heuristic ignores the writer's baseline (Stanford,
https://cs.stanford.edu/people/brando9/2026/05/04/em-dash-not-an-ai-fingerprint.html ; Rolling Stone,
https://www.rollingstone.com/culture/culture-features/chatgpt-hypen-em-dash-ai-writing-1235314945/ ). Models did
over-use it, and word tells (an earlier "delve", a reported "dependable") and over-polished prose that says little are
the stronger signal (Inc., https://www.inc.com/chris-morris/wondering-if-ai-wrote-that-document-these-are-the-surprising-new-clues/91413963 ;
Optimizely, https://www.optimizely.com/field-notes/articles/in-defense-of-the-em-dash-and-everything-else-on-this-ai-tell-trial/ ).
So de-slopping copy is about the texture, not a punctuation hunt - which is why long-form prose belongs to
humanize-science-writing (it already builds on Wikipedia's *Signs of AI writing*) and prose-voice.

## A starting ban-list for a model brief

Paste into a project's rules or a build brief, then edit for the subject. Defaults drift, so revisit it.

```
Design, for THIS subject (not a generic "modern/premium" look):
- Palette from the brief, the field or the hero art. No purple/indigo gradients, no gradient headline text,
  no untouched shadcn palette, no cream+terracotta or slate+neon-purple unless the subject calls for it.
- One or two chosen typefaces; no mid-headline serif-in-sans switch; load every face you declare.
- One primary action per block; comparables as table rows; no 50/50 hero on a docs/news/tool page.
- One small radius (4-6px); real borders over shadows; no glassmorphism, orbs or bokeh.
- One motion idea, where it means something; honour prefers-reduced-motion.
- One icon set at one stroke width; no emoji icons, no sparkle-for-AI.
- No invented proof: every number, logo, quote and avatar is real and sourced, or it is cut.
- No eyebrow kickers, 01/02 prefixes, or fake LIVE/SCROLL cues.
Copy: say each thing once; no "not just X, it's Y"; no elevate/seamless/unlock/at-scale/10x; label real actions.
Give the page one signature detail only this subject would have.
```

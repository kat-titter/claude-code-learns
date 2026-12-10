---
name: deslop-music
description: Strips the defaults that make a track, a lyric or a DJ set sound generated - the soprano lift, the choir on the drop, the loud intro, stock lyric words - for choices the piece justifies. States the shared de-slop principle and a pre-publish listening pass. Use before generating, picking a take or publishing music, or when it "sounds AI", "sounds like the last one" or is "too generic"
when_to_use: Before a music-generator prompt or lyric sheet, when choosing takes, before publishing a track or a set. Pages and copy are deslop-design; lining up two audio files is beat-align-audio.
---

# De-slop music

Why a track, a lyric or a set sounds generated, and how to fix it. This is the catalogue and the pre-publish pass for
sound; deslop-design is the same job for pages, and both rest on the principle below.

## The shared principle

Slop is the output anyone would have produced: the most likely result, which carries no information about who made
it. Art is a deviation from that default, made for a true reason, that a particular audience can decode. Noise is
deviation with no cause. Read the standing questions (true, one thing, chosen) through it:

- **Chosen.** The piece departs from the default on purpose, and the reason can be said in a sentence.
- **True.** The departure is caused by something real about the maker or the subject.
- **One thing.** The departures point the same way, so a listener can say the piece back.
- **For this audience.** The default is whatever this room expects, so the same choice is a surprise in one place and
  a cliche in another. Name the room, the hour and what plays around the piece before judging it.
- **On the edge.** Enough rule to set an expectation, then one break, placed where it carries the meaning. All rule
  is the default; all break is noise.
- **Checked by a receiver.** Nobody knows a piece decoded until someone has heard it. Listen, take the reaction,
  select; and keep the true thing as the anchor, because feedback alone pulls work back to the default.

## Gotchas

- **Trading a default for its opposite.** A take that came out too bright gets rewritten dark and mechanical; both
  are stock. Fix: name what was missing (ex. warmth, a human voice), not the reverse of what was there.
- **Explaining the image.** A lyric that states its own metaphor reads as a caption. Fix: one image per track, cut
  the line that explains it, and write fewer words than feels safe.
- **One well of metaphor.** Drawing every song from the same part of a life makes a catalogue sound like one song.
  Fix: list the other parts (work, family trade, a sport, a current project) and take the next image from there.
- **The generator rewrites the prompt.** Some generators rephrase the style text before they run and add
  instructions nobody wrote (ex. ad-libs, layered doubles). Fix: read the style text stored on the finished take,
  not the one that was typed, before diagnosing a take.
- **An edit makes a twin.** An in-tool edit yields a new take almost exactly as long as its parent, so length cannot
  say which take was published. Fix: record the take's ID and what changed at the moment of publishing.
- **Diagnosing without hearing.** A model reading prompts, lyric sheets and run times has not listened. Fix: say so,
  give each diagnosis a confidence, and let a person's ear settle it.
- **Over-correcting.** Stripping every hook, every repeat and every bright sound leaves a track nobody remembers.
  Cut to a choice, not to a void.

## Tells -> fixes

**Voice**
- **The default high lane**: a soprano lead, a chorus that lifts by pitch, a choir on the drop, pitched-up vocal
  chops, ad-lib runs. Fix: state register and placement in plain words (low alto, chest voice, narrow range), put
  what to avoid in the exclude field, and give the lift to the arrangement or to one named instrument.
- **A voice the singer does not have.** Fix: only notes and languages the named singer could perform; a second
  language as an accent the singer can pronounce, never as the line that carries the meaning.

**Lyric**
- **The shared vocabulary** (shadows, echoes, neon, fire, ashes, and near neighbours such as light, rise, burn).
  Fix: concrete objects from the subject's own life.
- **Every line an aphorism; the "not X, the Y" turn; the symmetrical triplet.** Fix: say it once, plainly, and let
  repetition do the work a slogan was doing.

**Arrangement**
- **Every section at one energy, nothing ever resting, a loud melodic intro, a fade-out.** Fix: three or four sounds
  at a time, a bar of silence that earns the drop, drums-only first and last phrases so it mixes, a hard stop.
- **A drop that is only the kick coming back.** Fix: each drop adds or changes one thing (the bass an octave down,
  a new rhythm under the same hook, a sound withheld until then).

**Sound**
- **A metallic sheen across the upper band and flat dynamics.** One vendor measures the 6-14 kHz share at 5-7% on
  heavy cases against 1-3% on professional masters; treat that as indicative. Fix: pick the take with the least of
  it, and repair after export, not by re-prompting.

**Catalogue and set**
- **Each new track sounds like the last**: same tempo, key, palette and entry. Fix: one sound only this track has;
  change at least two of tempo, key and lead instrument from the previous track.
- **A set that is a playlist**: repeats across mixes, no shape. Fix: an arc, a planned key and energy path, one
  surprise.

## When a tell is fine

- **The genre calls for it.** Gospel house wants the choir; a peak-time record wants the lift.
- **The test is the reason, not the mark.** A choice passes when the piece justifies it, it fits the one idea, and it
  is not a stock "tasteful" move on autopilot. Used once on purpose a tell reads as a decision; everywhere, as a
  template.

## The pass

The judgement, as steps that need no tool. Inputs: the brief (who it is for, the room, the hour, what plays around
it), the prompt, the lyric sheet and the takes.

1. **One thing.** Say the track's image, or the set's arc, in a sentence. If it takes two, cut one.
2. **Signature.** Name the one sound only this piece has. With the vocal muted, could it be anyone's? Then it is not
   finished.
3. **Reasons.** Tempo, key, each instrument and each drop get a sentence of why. No sentence means a default.
4. **Voice.** Check every sung line against the singer's range and languages.
5. **Count the stack.** Stock words, sections at one energy, the default intro: one on purpose is fine, several is
   the signal.
6. **One exception.** Break one of the piece's own rules once, and say what the break carries.
7. **Context.** The room, the hour, what it mixes out of and into.
8. **Takes.** At least four; read each take's stored style text; a person listens and notes fixes by timestamp.
9. **Lineage.** Record which take was published, its ID and every edit made to it.

Around the pass sit the steps that touch the world, each waiting for a yes from the person: asking them a question,
generating (it spends credits), playing audio (never out loud on someone else's machine unasked), and publishing.

## Sources

Checked 2026-12-10. Practice guides and one vendor measurement; none is a controlled study.

- Voice register and the "avoid" wording (practice guide):
  https://jackrighteous.com/blogs/guides-using-suno-ai-music-creation/change-voice-in-suno-without-restarting
- Growing a chorus by arrangement, not pitch (practice guide):
  https://jackrighteous.com/blogs/guides-using-suno-ai-music-creation/how-to-make-suno-sound-like-your-real-voice-2026
- The shared lyric vocabulary across models (opinion, with examples):
  https://dev.to/manoranjan_xuseen/why-every-ai-lyrics-generator-writes-the-same-chorus-5557
- The 6-14 kHz sheen figures (vendor measurement):
  https://masterforge-app.pages.dev/blog/ai-artifacts/

## Provenance

Built 2026-12-10 from a working session making generator tracks, and from the spine of deslop-design (a tell is a
default nobody chose; the fix is a choice the subject justifies).

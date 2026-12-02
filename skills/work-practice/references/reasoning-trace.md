# Reasoning trace

A trace is a short protocol that puts a conclusion's assumptions, rules and checks where a reader can audit them, one
clause per line. It is not a dump of how the model computed the answer, which nobody can read; it is the argument the
answer has to survive, written so a missing line shows. work-practice §4 says when one goes in the reply: advice, a
decision someone will act on, or "trace?".

## The lines, in order

| line | holds | tag it with |
|---|---|---|
| `ASSUME` | something the answer takes as given and did not check, one per line | `asked` or `guessed` |
| `FACT` | a fact the answer uses | `retrieved`, `measured` or `from memory` |
| `IF ... THEN` | the rule that turns facts into the answer | |
| `CASE` | one real instance run through the rule, with its numbers | `computed` |
| `DEVIL` | the opposite conclusion argued as its best defender would, and why it loses or ties | |
| `SO` | the conclusion | a confidence, `~85%` |
| `WEAK` | what would flip the conclusion | |
| `CHECK` | only when a second checker ran: what it was given and what it found | |

## Rules

- **No `CASE`, no `SO`.** A conclusion that was never run on an instance is a guess dressed as a result.
- **An `ASSUME` that would flip the `SO` goes to `WEAK` too**, or becomes a question for the person when it is
  theirs to answer.
- **`DEVIL` sets the confidence.** It loses on the facts: keep the confidence and say why it loses. It ties: drop
  under about 60% and name what would settle it. It wins: the `SO` changes.
- **A second checker gets the `FACT`, `CASE` and `SO` lines, not the reasoning**, so it can fail the conclusion
  rather than agree with the path. Only when the stakes are high or the confidence is under about 70% (§4).
- **Ten lines at most.** A longer trace is two questions; split it.
- **Numbers in a `CASE` are computed**, by running them where they matter, never rounded toward the point.

## Example: the bug that started it (2026-12-02)

What went out, with the hole showing:

```
ASSUME  more dawn light is good for sleep       (guessed, and unflagged)
FACT    June sunrise 5:49; December 7:23         (retrieved)
IF      more light THEN more benefit
SO      open the curtains in summer, close them in winter
        -- no CASE, no DEVIL, no confidence
```

What it should have been:

```
ASSUME  wake around 7:30                         (guessed)
ASSUME  streetlight the same every night          (guessed)
FACT    June sunrise 5:49; December 7:23         (retrieved)
IF      the sun rises before waking THEN its light lands during sleep: a cost
IF      the sun rises near waking THEN it works as an alarm: a benefit
CASE    June: 5:49 is 1h41 before 7:30: cost     (computed)
CASE    December: 7:23 is 7 min before 7:30: alarm
DEVIL   open in summer, since morning light sets the body clock.
        Loses: the clock wants that light on waking, not during sleep
SO      closed in summer, open in winter         ~85%
WEAK    waking before sunrise in June; a streetlight aimed at the bed
        (then a mask, in any season)
```

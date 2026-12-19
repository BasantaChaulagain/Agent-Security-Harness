# Experiment Prototype

A single script that tries an approach on real inputs and prints what happened. Use this when the question is **whether something works, and how well**: the kind of thing that sounds right in discussion and is settled only by running it.

## When this is the right shape

- "Would a simple heuristic catch these cases, or do we need something heavier?"
- "How many of the benign cases does this rule wrongly block?"
- "Is this library / model / API good enough to build on?"
- "Which of these two approaches does better on our cases?"

If the question is how a state model behaves under a sequence of actions, use [LOGIC.md](LOGIC.md). If it is what something should look like, use [UI.md](UI.md).

## Process

### 1. Write the question and the prediction

At the top of the script, in a comment: the question, and what you expect the answer to be before running anything. A prediction written first is what lets the result surprise you; a number with no prediction always looks reasonable.

Name the **decision** the answer feeds: "if it catches most of them, we build it as a rule; otherwise we look at a classifier." An experiment whose every outcome leads to the same next step needs no running.

### 2. Fix the inputs

Choose the cases before writing the approach, and use real ones: the project's existing cases or data, or examples taken from a cited source. Include cases the approach should get right, cases it should leave alone, and the awkward ones in between. A handful of well-chosen cases beats a large pile.

Pin everything that could vary between runs: seed, model version, input order.

### 3. Write one script

One file, top to bottom: load inputs, apply the approach, print results. Call into the real codebase where that is quicker than re-implementing; copy and hard-code where it isn't.

Print a row per case (the input, what the approach did, what was expected, match or not), then a summary line with the counts. The per-case rows matter more than the summary: the cases that failed are where the learning is.

### 4. Run it and read the failures

Run it. Read every wrong case and say why it went wrong: a flaw in the approach, a flaw in the case, or a flaw in the expectation. Compare the outcome with the prediction from step 1.

If the result looks too good, suspect the experiment first: check that the approach cannot see the expected answer, and that the cases weren't chosen to suit it.

### 5. Capture the answer and the prototype

Write down the verdict: the question, the result with its numbers, the cases it ran on, and the command that reproduces it. State how far the result reaches: a handful of hand-picked cases supports "worth building", and supports no claim about performance. Then capture the prototype the way the [SKILL](SKILL.md) describes.

## Anti-patterns

- **Don't tune until it passes.** Adjusting the approach against the same cases you score it on measures your patience, not the approach. If you tuned, say so in the verdict, or hold some cases back.
- **Don't build the harness.** No config system, no plugin interface, no CLI flags. The script answers one question once.
- **Don't report only the summary.** A bare percentage hides which cases failed and why.
- **Don't generalise from the prototype.** It tells you whether to build the real thing; the real evaluation is what produces numbers worth reporting.

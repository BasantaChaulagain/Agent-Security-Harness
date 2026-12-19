---
name: code-review
description: "Review the changes since a fixed point (commit, branch, tag, or merge-base) along two axes: Validity (could this change make a reported result wrong or impossible to reproduce?) and Spec (does the code match what the originating issue/spec asked for?). Runs both reviews in parallel sub-agents and reports them side by side. Use when the user wants to review a branch, a PR, work-in-progress changes, or asks to \"review since X\"."
---

Two-axis review of the changes since a fixed point the user supplies. This is research code: the review protects the **results**, and leaves style alone.

- **Validity**: could this change make a reported result wrong, or impossible to reproduce?
- **Spec**: does the code faithfully implement the originating issue / spec?

Both axes run as **parallel sub-agents** so they don't pollute each other's context, then this skill aggregates their findings. Start every sub-agent with a fresh context window.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`.

## Process

### 1. Pin the fixed point

Whatever the user said is the fixed point (a commit SHA, branch name, tag, `main`, `HEAD~5`, etc.). If they didn't specify one, ask for it.

The diff is `git diff --merge-base <fixed-point>` plus the untracked files (`git ls-files --others --exclude-standard`). List the commits with `git log <fixed-point>..HEAD --oneline`.

Before going further, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty. A bad ref or empty diff should fail here, not inside two parallel sub-agents.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. Issue references in the commit messages (`#123`, `Closes #45`, GitLab `!67`, etc.), fetched via the workflow in the tracker doc.
2. A path the user passed as an argument.
3. A spec file under `docs/`, `specs/`, or `.scratch/` matching the branch name or feature.
4. If nothing is found, ask the user where the spec is. If they say there isn't one, the **Spec** sub-agent will skip and report "no spec available".

### 3. Assemble the validity baseline

The Validity axis carries the **validity baseline** below: the ways research code produces a number that looks fine and is wrong. Each item reads _what it is_ → _how to fix_. Every finding must name the result it puts at risk; a hunk that touches no result has no validity finding.

- **Metric bug**: a reported number is computed wrongly: wrong denominator, swapped labels, an off-by-one, errors or skipped cases counted as passes. → recompute by hand on one small example and assert it.
- **Silent failure**: an exception swallowed, a default returned, or a case skipped, so the run finishes and the number is quietly wrong. → fail loudly, or count and report what was skipped.
- **Leakage**: the thing being evaluated can see the answer: the expected verdict reaches the code under test, or a rule is written against the exact cases it is scored on. → separate what the system sees from what the scorer sees; say so when a rule was tuned on the evaluation cases.
- **Nondeterminism**: unseeded randomness, wall-clock time, network calls, or dependence on dictionary or filesystem order, inside a run reported as deterministic. → seed it, pin it, sort it, or report the variance.
- **Unrecorded conditions**: the result depends on a config, version, model, seed or input file that is not saved beside it. → write the conditions into the run's output.
- **Stale artifact**: a result is read from a cache or an old output file where it should be regenerated. → regenerate, or record which run produced it.
- **Overclaim**: a comment, README line, or report says more than the code measures. → reword the claim to what was measured.

If the repo documents its own evaluation rules (a `CONTRIBUTING.md`, an evaluation or methodology doc), add them to the baseline; where they disagree with it, the repo wins.

### 4. Spawn both sub-agents in parallel

Issue both sub-agent calls together, in the foreground, and aggregate the reports they return.

**Validity sub-agent prompt** should include:

- Both diff commands and the commit list.
- The **validity baseline from step 3** pasted in full (the sub-agent has no other access to it), plus any repo evaluation docs you found.
- The brief: "This is research code. Report every place the diff could make a reported result wrong or impossible to reproduce. For each finding: name the baseline item, quote the hunk, name the result at risk, and say whether you confirmed it by running something or only read it. Report only findings that bear on a result: naming, duplication, structure and test coverage belong in the report only when they hide one."

**Spec sub-agent prompt** should include:

- Both diff commands and the commit list.
- The path or fetched contents of the spec.
- The brief: "Report: (a) requirements the spec asked for that are missing or partial, starting with its Evaluation section; (b) work in the diff that wasn't asked for and goes beyond the MVP (scope creep); (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding."

If the spec is missing, skip the Spec sub-agent and note this in the final report.

### 5. Aggregate

Present the two reports under `## Validity` and `## Spec` headings, verbatim or lightly cleaned. Do **not** merge or rerank findings, because the two axes are deliberately separate (see _Why two axes_).

End with a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any). Don't pick a single winner across axes: that's the reranking the separation exists to prevent.

## Why two axes

A change can pass one axis and fail the other:

- Code that measures correctly but answers a different question from the one asked → **Validity pass, Spec fail.**
- Code that builds exactly what the spec asked, with a number nobody can trust → **Spec pass, Validity fail.**

Reporting them separately stops one axis from masking the other.

---
name: to-spec
description: "Turn the current conversation into a research spec and publish it to the project issue tracker: no interview, just synthesis of what you've already discussed."
disable-model-invocation: true
---

This skill takes the current conversation context and codebase understanding and produces a spec for a piece of research work: a question, the MVP that answers it, and how the answer gets measured. Do NOT interview the user; just synthesize what you already know.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`.

## Process

1. Explore the repo to understand the current state of the codebase, if you haven't already. Use the project's domain glossary vocabulary throughout the spec, and respect any ADRs in the area you're touching.

2. Sketch the **evaluation**: what gets measured, on which inputs, compared against what, and which outcome would count as a yes, a no, or no answer at all. Prefer an evaluation the repo can already run over a new one.

Check with the user that this evaluation matches their expectations.

3. Write the spec using the template below, then publish it to the project issue tracker.

<spec-template>

## Research Question

What we want to learn or show, in one or two sentences, and why the answer matters to the project.

## Expected Outcome

What we think the answer is, and why. Write "exploratory" when there is no prediction yet.

## MVP

The smallest thing we can build that answers the question, described as what someone runs and what they see. Everything beyond this belongs in Out of Scope.

## Approach

A list of decisions that were made about how to build it. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Data and file formats, schemas, configs
- Assumptions and simplifications, each marked as one
- Prior work this builds on, linked

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, schema, type shape, rule format), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

## Evaluation

How we will know. Include:

- **Measure**: the metric or observation, defined precisely enough to compute by hand on one example
- **Inputs**: the cases, dataset, or scenarios it runs on, and where they come from
- **Baseline**: what the result is compared against (the current behaviour, no defence, a prior paper's number)
- **Success criteria**: the result that counts as a yes, the result that counts as a no
- **Threats to validity**: what could make the number misleading, known now

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Open questions, related work to read, anything else.

</spec-template>

---
name: ask-matt
description: Ask which skill or flow fits your situation. A router over the skills in this repo.
disable-model-invocation: true
---

# Ask Matt

You don't remember every skill, so ask.

Before stating what a skill does or recommending a step be skipped, read that skill's SKILL.md: the summaries here are for orientation only.

These skills are tuned for a **research project heading for an MVP**: the product of the work is a trustworthy result, reached by the shortest path. Code is verified by running it and reading the output, and reviewed for whether its numbers can be trusted.

A **flow** is a path through the skills. Most paths run along one **main flow**, and two **on-ramps** merge onto it. Everything else is standalone, or a vocabulary layer that runs underneath.

## The main flow: question → result

The route most work travels. You have a question or an idea and want it answered or built.

1. **`/grill-with-docs`** sharpens the idea by interview, until it is a question with an MVP that answers it. Start here whenever you are **working in a working directory**: it's stateful, retaining what it learns in `GLOSSARY.md` and ADRs. (No working directory? Use `/grill-me` instead, covered under Standalone.)

   When the idea leans on what already exists (prior work, a spec, a benchmark, a library), run **`/research`** first or alongside: a background agent reads the primary sources and leaves a cited note in the repo to take into the grilling.

2. **Branch: can you settle every question in conversation?** If a question needs a runnable answer (will this approach work, how well, does this state model hold up), detour through a prototype, bridged by **`/handoff`** in both directions (see Phase boundaries):
   - **`/handoff`** out, then open a fresh session against that file,
   - **`/prototype`** to answer the question with throwaway code. Its **experiment** branch is the usual one here: one script, real cases, a prediction written before the run,
   - **`/handoff`** back what you learned, and reference it from the original idea thread.

3. **Branch: is this a multi-session build?**
   - **Yes** → **`/to-spec`** (turn the thread into a spec: research question, MVP, approach, evaluation), then **`/to-tickets`** to split it into tracer-bullet tickets, each declaring its **blocking edges**. Then work the tickets one of two ways:
     - **`/implement`** per ticket, **`/clear`ing context between each one**. Each run needs only its ticket and the spec, so the last one's context is disposable.
     - **`/implement-spec`** for the whole spec in one run. It reads the tickets as a **task graph**, runs implementer subagents across the ready **frontier** in parallel, lands everything on one **integration branch**, and runs the spec's evaluation once at the end. Reach for it when you'd rather orchestrate the build than drive each ticket yourself.
   - **No** → **`/implement`** right here, in the same context window.

   Either way, the code gets built the **shortest path**, verified with a **smoke check** (one end-to-end run through the project's own entry point), and closed out with **`/code-review`**, a two-axis review of the diff: **Validity** (could this make a reported result wrong or impossible to reproduce?) and **Spec**. Reach for `/code-review` on its own whenever you want to review a branch or PR against a fixed point.

   When the work goes up as a pull request, **`/pr`** shapes the body: the smallest visual that shows the change, before/after evidence with the command that reproduces it, and whether earlier results stay comparable. It's model-invoked, so the agent reaches for it whenever it writes a PR.

4. **`/retro`** closes the loop. After a build, and especially one that went sideways, it looks back over the session and suggests changes to the agent's **environment**, not the code: navigation pointers, guards on results, reproducibility helpers, where to record dead ends.

### Context hygiene

Keep steps 1–3 in **one unbroken context window** (don't compact or clear until after `/to-tickets`) so the grilling, spec, and tickets all build on the same thinking. Each `/implement` then starts fresh, working from the ticket and its spec. Run `/retro` in the session it's looking back on, before you clear; after clearing, point it at that session's log instead.

The limit on this is the **[smart zone](https://www.aihero.dev/ai-coding-dictionary/smart-zone)**: the window (~150k tokens on state-of-the-art models) within which the model still reasons sharply. If a session approaches it before `/to-tickets`, don't push on degraded; `/compact` at the nearest phase boundary and carry on (see Phase boundaries).

## On-ramps

A starting situation that generates work, then merges onto the main flow.

- **Something's broken, or a number looks wrong** → **`/diagnosing-bugs`**. For the hard ones: the bug that resists a first glance, the intermittent flake, the result nobody believes. It refuses to theorise until it has a **tight feedback loop** (one command that already goes red on *this* bug), always keeps "the code is right and the expectation is wrong" on its list of hypotheses, and after the fix traces which recorded results the bug touched.

- **A huge, foggy effort, too big for one session** → **`/wayfinder`**, the most cognitively demanding flow here. When the way from here to the destination isn't visible yet, it charts a **shared map** of **decision tickets** on the issue tracker (research, prototype, grilling, task) and resolves them one at a time, producing **decisions, not deliverables**, until the fog is pushed back and the way is clear. Save it for the effort you can't hold in one session.

  When the map clears, **it hands off, it doesn't build**: merge onto the main flow at **`/to-spec`**, which collapses the map's linked decisions into a buildable plan, then `/to-tickets` and `/implement` as usual.

## Writing it up

Turning results into something others read: a report, a paper section, a post.

- **`/writing-fragments`** is the explore half: an interview that mines raw fragments into one file, with no structure imposed.
- **`/writing-shape`** and **`/writing-beats`** are the exploit half, two ways to turn a pile of raw material into an article. `/writing-shape` argues the piece into shape paragraph by paragraph from a chosen opening; `/writing-beats` walks it as a journey, offering two or three next beats at each step. Both make sure every concept is grounded before the text leans on it.

## Codebase health

- **`/improve-codebase-architecture`** is for when adding the next experiment has started to hurt: one new rule or metric means edits in many places. It surfaces at most three **deepening opportunities**; picking one _generates an idea_ you can take into the main flow at `/grill-with-docs`. In an MVP, reach for it rarely.

## Vocabulary underneath

Two model-invoked references that run *beneath* the other skills, each the single source of truth for its vocabulary. Reach for them directly when the **words**, not the process, are the problem; or let the skills above pull them in.

- **`/domain-modeling`**: sharpen the project's *domain* language: challenge a fuzzy term, resolve an overloaded word, record a hard-to-reverse decision as an ADR. It's the active discipline `/grill-with-docs` drives to keep `GLOSSARY.md` a clean glossary.
- **`/codebase-design`** is the deep-module vocabulary (module, interface, depth, seam, adapter, leverage, locality) for designing a module's *shape*: a lot of behaviour behind a small interface at a clean seam. `/improve-codebase-architecture` speaks it.

## Phase boundaries

A **phase** is a chunk of work inside a session: the grilling, the implementation, the evaluation. At the **boundary** between two of them you have five options, and picking between them is the fuzziest decision in this whole map:

- **Continue**: stay put. Costs nothing, loses nothing.
- **`/clear`**: empty the window, when nothing here matters to what's next.
- **`/handoff`** writes a portable markdown file. Narrow: only for a **new harness**, a **new directory**, a **colleague**, or forking a side task **mid-phase**. What it buys is portability. **`/claude-handoff`** does the same and immediately launches a background agent seeded with it.
- **Subagent**: send a tightly-scoped task to its own window and get a report back.
- **`/compact`** compresses this context and seeds a fresh session with it. The **default**, at the bottom of the tree rather than the first reach.

Read [PHASE-BOUNDARIES.md](PHASE-BOUNDARIES.md) for the ordered tree: the five questions, the reasoning behind each branch, and why the primary-source cost makes **Continue** the one to rule out first. Make the decision **at** a boundary; mid-phase, continue or split the rest into subagents.

## Standalone

Off the main flow entirely.

- **`/grill-me`**: the same relentless interview as `/grill-with-docs`, but **stateless**: it saves nothing locally and builds no `GLOSSARY.md`. Reach for it when you are **not working in a working directory**. If you are in one, use `/grill-with-docs` instead.
- **`/grilling`** is the interview primitive itself: rounds, the frontier, facts are the agent's job and decisions are yours. `/grill-me` and `/grill-with-docs` are the two named ways in, and `/wayfinder` and `/improve-codebase-architecture` run it internally.
- **`/prototype`** is a small, throwaway program that answers one question: does this approach work on real cases, does this state model feel right, what should this look like. The answer folds into the real code, and the prototype itself is kept as a **primary source** on a `prototype/<name>` branch out of main.
- **`/research`**: delegate reading legwork to a **background agent**: it investigates a question against **primary sources** (papers, specs, benchmarks, source code), separates what a source claims from the evidence behind it, and leaves a cited Markdown file in the repo.
- **`/to-questionnaire`** comes in when the thing blocking you isn't in your head or the codebase but in **someone else's** (a collaborator, an advisor, a domain expert), and it writes them a questionnaire to fill in.
- **`/teach`**: learn a concept over multiple sessions, using the current directory as a stateful workspace. Run it in its own directory, outside this repo.
- **`/wizard`** is for the steps only a **human** can take: setting up API keys and credentials, clicking through an unfamiliar third-party dashboard. It generates an interactive bash script that opens each URL, captures each value, and writes it into `.env`.
- **`/wait-what`** is the corrective for a message that didn't land. Use it mid-conversation, inside any other skill, and the agent re-pitches what it just said with the context you were missing, in plain English, using the `GLOSSARY.md` vocabulary.
- **`/git-guardrails-claude-code`** installs a hook that blocks destructive git commands (push, hard reset, clean) before the agent runs them.
- **`/writing-for-agents`** is the reference for writing documents agents consume: skills, AGENTS.md, pointed-at docs.

## Precondition

**`/setup-matt-pocock-skills`**: run before your first flow to configure the issue tracker and doc layout the other skills assume. Custom issue trackers also work.

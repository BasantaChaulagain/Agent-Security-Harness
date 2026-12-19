---
name: research
description: Investigate a question against high-trust primary sources (papers, specs, benchmarks, source code) and capture the findings as a cited Markdown file in the repo. Use when the user wants a topic or related work researched, a literature review, docs or API facts gathered, or reading legwork delegated to a background agent.
---

Spin up a **background agent** to do the research, so you keep working while it reads. Start it with a fresh context window, and give it the question and what the answer will be used to decide.

Its job:

1. Investigate the question against **primary sources**: the paper itself, the benchmark's repo and data, the official spec or docs, the source code. A blog post or summary of one is a lead to the source that owns the claim, never the citation. Cite only sources opened in this session.

2. For every source that matters, record three things, kept apart:
   - **Claim**: what the source says, in its own terms.
   - **Evidence**: what the claim rests on: the setup, the data, the numbers, the sample size. Write "asserted, no evidence given" where that is the case.
   - **Bearing**: what it means for our question.

3. Mark each finding **verified** (you ran or read the thing yourself: executed the code, checked the dataset, read the implementation) or **reported** (the source says so). A number copied from an abstract is reported.

4. Write the findings to a single Markdown file:
   - Lead with a direct answer to the question, in a few sentences, with how confident it is.
   - Then the findings, each with its citation: a link, and the version that was read (arXiv version, commit, release, or access date).
   - Then **where sources disagree**, and **what nobody has measured**: the gaps are often the most useful part.
   - End with **what this changes for us**: the decisions or next steps the findings point to.

5. Save it where the repo already keeps such notes; match the existing convention, and if there is none, use `docs/research/<topic-slug>.md` and say where.

Done when every claim in the file traces to a cited source, every finding is marked verified or reported, and the opening answer follows from the findings beneath it.

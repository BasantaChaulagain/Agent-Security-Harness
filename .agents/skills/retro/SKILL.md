---
name: retro
description: "Conduct a retrospective on a coding or research session."
disable-model-invocation: true
---

The user has asked for a **retrospective**. You are suggesting improvements to the agent's **environment** to improve future runs.

This is a research project heading for an MVP, so weigh every candidate by one question: would it have got us to a trustworthy result sooner? Process that only makes the code tidier is not a candidate.

## Steps

1. Call the Skill tool with `writing-for-agents` for the style guide to steering files.

2. Read the primary sources for the session the user specifies. This may mean searching through session logs on this machine. If the user doesn't specify a session, default to the current one.

3. Look for candidates for improvement in these categories.

- **Navigation**: how easy was it for the agent to find the right files? Are there hidden dependencies between files? Would a **navigation pointer** make it easier? _Use when_ the session took a long time to find a piece of information.
- **Result guards**: did the agent make a mistake that corrupted a result, or nearly did, which one cheap deterministic check would have caught? An assertion inside the run, a schema check on input files, a known-answer case in the evaluation. Propose the single cheapest guard for the mistake that happened. _Use when_ a wrong or untrustworthy number was produced, or caught late.
- **Reproducibility**: was a result hard to re-create? A missing command, an unrecorded config or seed, an environment step that lived only in someone's head. Propose the script, run log, or README line that makes it one command. _Use when_ the session spent time rebuilding how an earlier result was produced.
- **Review rules**: should the `code-review` skill's validity baseline gain an item, or lose one that keeps firing on nothing? _Use when_ the review missed a mistake that bore on a result, or raised noise.
- **Dead ends**: did the session rediscover something already tried and ruled out? Propose where the negative result should be written down (a research note, an ADR, the ticket) so the next session finds it. _Use when_ time went on an approach that an earlier session had already rejected.
- **Global AGENTS.md**: are there steering instructions that belong in a skill or a doc instead? _Use when_ the AGENTS.md file is particularly large - in the repo OR the user's global scope.
- **Tool economy**: did the agent make expensive tool calls that could be streamlined? Is there any custom tooling (CLI's, MCP's) that is particularly token-inefficient? _Use when_ the agent made an expensive tool call.
- **No-ops**: look for instructions in steering files that don't modify the agent's behavior. _Use when_ the steering files are large and unwieldy.
- **Information access**: look for opportunities to increase the agent's access to information. Teeing run logs to a file, saved outputs of earlier runs, local copies of papers and specs. _Use when_ a crucial piece of information was not available to the agent.

4. Present these candidates to the user, in order of how much time or trust each would have saved.

## Reference

### Implementation vs Review

Remember that all work goes through two stages: implementation and review. The implementation agent has the most **context pressure**. They are responsible for exploration, writing code, and debugging failures.

The review agent has the least context pressure - it receives a diff, so no exploration needed.

This means that the review agent should be responsible for checking validity, not the implementation agent: put a new rule in the review's baseline before putting it in front of the implementer.

### Files

You have access to several files in the repo:

- `CLAUDE.md`/`AGENTS.md`: these files are pushed to the context window of any agent working in this repo. They should be used incredibly sparingly, usually only for **navigation pointers** to other files.
- Docs: use docs as reference files, pointed to by other files. Look for existing docs before writing new ones.
- Skills: use skills for docs (since their description goes into the agent's context window), or for user-invoked commands. Follow the advice in the `writing-for-agents` skill.

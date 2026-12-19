---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

## Build the shortest path

This is research code heading for an MVP. Build the **shortest path** to something that runs and answers the ticket's question. Hard-code, inline and special-case freely; generalise when a second use actually arrives.

## Verify with a smoke check

A **smoke check** is one run of the changed path, end to end, through the project's own entry point (its CLI, script or evaluation run), with the output read by you. Run one as soon as the path exists, and one more when the work is done. Report the command and what it printed.

Automated tests are the exception here. Write one only for logic that produces a **reported number** (a metric, a score, a verdict), where a silent bug would corrupt results: one test on a known-answer example is enough. Where tests already cover files you changed, run those once at the end.

## Record the evidence

When the work changes a measured result, record the **evidence** in the ticket or the commit message: the command, the config or seed it ran with, and the numbers before and after.

## Finish

Commit your work to the current branch.

Then call the Skill tool with "code-review" to review all commits made in this session. Commit any fixes on top.

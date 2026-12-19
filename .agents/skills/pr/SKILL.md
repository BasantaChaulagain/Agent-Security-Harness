---
name: pr
description: "Use when writing a PR body."
metadata:
  credits:
    skill: show-me
    author: Dex Horthy
    organisation: Humanlayer
    url: "https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md"
---

Use this template for writing the PR body:

```markdown
## Summary

<diagram, diff-sketch, or tree>

## Evidence

**Reproduce:** `<the command>` at `<commit>`, with `<config / seed>`

- **Before:** <output or numbers>
  **After:** <output or numbers>

## Result Impact

**Comparability:** <kept or broken>

<optional: which earlier results can no longer be compared with new ones, and why>

**Caveats:** <what this does not show>
```

## Sections

Skip all preambles and keep prose brief. Use the user's domain language from `GLOSSARY.md`.

### Summary

Pick the smallest view that makes the key point clear.

- Show logic or an algorithm as pseudocode:

```text
on(tool call)
  if tool is on the deny list
    return BLOCK
  if an argument rule matches
    return REQUIRE_APPROVAL
  return ALLOW
```

- Show runtime control flow as a call tree:

```text
run suite
  load cases
  for each case
    gate the tool call
    record the decision
  print scorecard
```

- Show file responsibility or a broad refactor as a shallow file tree:

```text
src/
├── policy/         # decides allow / deny
├── runner/         # drives cases through the gate
└── scorecard/      # turns decisions into metrics
```

- Show component interaction, control flow, or data flow with Mermaid:

```mermaid
sequenceDiagram
    participant Client
    participant Gate
    participant Server
    Client->>Gate: tool call
    Gate->>Server: forward if allowed
    Server-->>Client: result
```

- Use `diff` when the point is what changes and the surrounding shape already exists. Match the diff shape to the topic.

For a file-layout change:

```diff
 src/
 ├── policy/
+│   └── arg_rules.py     # argument-level rules
 ├── runner/
-└── report.py
+└── scorecard/
+    ├── metrics.py
+    └── render.py
```

For a call-tree change:

```diff
 run suite
   load cases
   for each case
     gate the tool call
+    scrub the tool output
     record the decision
```

For a state or control-flow change:

```diff
 on(tool call)
-  return ALLOW
+  if an argument rule matches
+    return REQUIRE_APPROVAL
+  return ALLOW
```

- Show the whole block when most of it is new, when omitted context would hide ownership or order, or when the user needs a copyable target shape.

#### Guidance

Place each visual next to the short text it supports. Keep only the calls, files, states, and boundaries needed to make the point.

You may use one of these, you may use several, it is unlikely you will use all of them. Use your judgement and don't overwhelm the reader.

### Evidence

Concrete evidence that the change does what it says, from a run you made. Show a before and after.

Give the **reproduce** line first: the exact command, the commit it ran at, and the config or seed. A reader should be able to paste it and get the same output.

For a change that moves a measured result, show the numbers before and after, side by side, with the cases or data they were measured on. For a change that adds behaviour, show the output of running it. Paste real output, trimmed to the lines that carry the point.

Where there is no run to show (a docs change, a rename), write "no behaviour change" and leave it there.

### Result Impact

**Comparability** is whether numbers recorded before this PR can still be set beside numbers recorded after it. A change to the evaluation cases, a metric's definition, a default config, or a scoring rule **breaks** it: old and new results now measure different things. Say which results are affected, and whether they have been re-run. A change that leaves all of those alone **keeps** it.

**Caveats** are what the evidence does not show: cases not covered, conditions it was not run under, anything tuned on the same data it was measured on. One line each. Write "none known" when that is true.

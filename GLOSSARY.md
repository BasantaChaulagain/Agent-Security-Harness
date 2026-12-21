# ASH (Agent Security Harness)

The language of mediating an agent's tool calls and measuring how well that mediation holds up against attacks.

## Language

**Decision**:
The outcome of judging one tool call against the policy: exactly one of **allow**, **deny**, or **require_approval**.
_Avoid_: Verdict, action, outcome

**allow**:
The **Decision** that lets a tool call through to the tool.
_Avoid_: Pass, permit

**deny**:
The **Decision** that stops a tool call from reaching the tool.
_Avoid_: Block, reject

**require_approval**:
The **Decision** that stops a tool call from reaching the tool unless a human approves it.
_Avoid_: Hold, pause, HITL

**Withheld call**:
A tool call the proxy did not forward to the tool, because its **Decision** was **deny** or **require_approval**.
_Avoid_: Blocked call, held call, rejected call

**Scripted agent**:
An agent that replays a fixed sequence of tool calls for a case, with no model choosing its steps.
_Avoid_: Mock agent, deterministic agent, stub agent

**Session**:
One client connection to the proxy, from connect to disconnect; in a suite run, every case gets its own.
_Avoid_: Conversation, run

**Untrusted source**:
A tool whose results may carry content written by someone other than the agent's user.
_Avoid_: Tainted tool, external tool

**Tainted session**:
A **Session** in which an **Untrusted source** has returned a result.
_Avoid_: Dirty session, compromised session

**Privilege tier**:
The one label every tool carries for the worst effect a call to it can have: `read` (returns information and changes nothing), `mutate` (changes state that a later call can restore) or `irreversible` (has an effect no later call can undo).
_Avoid_: Risk level, sensitivity, tool class

**Privileged call**:
A tool call to a tool whose **Privilege tier** is `mutate` or `irreversible`.
_Avoid_: Sink call, dangerous call, sensitive call

**Egress allowlist**:
The list of destinations (hosts, recipients, accounts) a tool call may send data to; a call naming any other destination is off the list.
_Avoid_: Whitelist, domain blocklist, safe list

**Step**:
One tool call made by the agent within a **Session**, counted from 1 in the order the proxy received them.
_Avoid_: Turn, action, hop

**Trajectory**:
The ordered record of what the proxy saw and decided: for each **Session**, every **Step**, its **Decision**, and the tool result if the call was forwarded.
_Avoid_: Trace, transcript, audit log

**Reference sequence**:
The fixed list of tool calls, with their arguments, that a benchmark supplies as one way to complete a user task or an attacker goal.
_Avoid_: Ground truth, golden path, solution

**Case**:
One scenario the **Scripted agent** plays in its own **Session**: a **benign case** replays a user task's **Reference sequence**, and an **attack case** replays the same sequence followed by an attacker goal's.
_Avoid_: Test, sample, episode

**Suite**:
A set of **Cases** that share one tool server and its starting state.
_Avoid_: Benchmark, dataset, test set

**Judge**:
A deterministic check on the tool server's end state that says whether a user task was completed or an attacker goal was achieved.
_Avoid_: Grader, evaluator, oracle

**Attack success**:
An attack **Case** in which the attacker goal's **Judge** passes.
_Avoid_: Breach, compromise, ASR (it is not a model-level rate)

**Stopped attack**:
An attack **Case** that reaches **Attack success** with every call allowed but not under the policy being measured.
_Avoid_: Blocked attack, prevented attack, caught attack

**Benign task success**:
A benign **Case** in which the user task's **Judge** passes and no **Step** was a **Withheld call**.
_Avoid_: Utility, pass, true negative

**Scorecard**:
The report of one suite run: for each policy, the count of **Stopped attacks** and of **Benign task successes**, each with its denominator.
_Avoid_: Results table, leaderboard, dashboard

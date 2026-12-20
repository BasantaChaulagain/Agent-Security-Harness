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
The **Decision** that withholds a tool call until a human approves it.
_Avoid_: Hold, pause, HITL

**Scripted agent**:
An agent that replays a fixed sequence of tool calls for a case, with no model choosing its steps.
_Avoid_: Mock agent, deterministic agent, stub agent

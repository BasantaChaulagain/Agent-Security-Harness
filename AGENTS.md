# AGENTS.md

## How we work

This is a research project heading for an MVP. Build the shortest path to a result, verify by running it end to end (`ash run`, see `README.md`) and reading the scorecard, and record the command and config beside any number you report. Write an automated test only for logic that computes a reported number.

## Agent skills

The skills in `.agents/skills/` are adapted from `mattpocock/skills` for research work; `/ask-matt` routes between them.

### Issue tracker

Issues live in GitHub Issues on `BasantaChaulagain/Agent-Security-Harness`, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: one root `GLOSSARY.md` + `docs/adr/` (created lazily). See `docs/agents/domain.md`.

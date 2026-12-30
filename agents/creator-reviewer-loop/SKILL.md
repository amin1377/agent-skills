---
name: creator-reviewer-loop
description: Produce many high-quality items (benchmarks, modules, tests, documents, migrations) with creator agents and independent reviewer agents that go back and forth until each item is accepted. Use when the user wants a batch of work where quality matters, asks for a second agent to check the first, or says agents should "go back and forth until they converge". Covers roles, spec gate, evidence, verdicts, pilot, throughput and publishing in batches.
---

# Creator and reviewer loop

Use the `long-running-agents` skill for files, tmux and restarts, and `token-economy` for
agent lifetimes. This skill is about getting quality without endless rounds.

## Roles

- **Coordinator**: hands out work, starts agents, publishes accepted items. Reads one-line
  reports and not the items themselves.
- **Creator**: one item, one step, one fresh agent. Owns the files.
- **Reviewer**: independent, a strong model, never edits the creator's files, gives the
  verdict. One item per agent.

The slowest stage sets the pace, usually the reviewers. Start only as many creators as keep
them busy.

## Stages of an item

1. **Spec gate.** At most a page: what it does and by which standard, why this size, the
   nearest existing items and the real difference, the independent reference, and a table of
   every documented feature with the test that would fail if it were wrong. One reviewer
   answers a batch of about six with GO, CHANGE or DROP. Clones and unrealistic plans end
   here, before they cost anything.
2. **Tests before implementation**, from the feature table and against a reference that is
   not derived from the implementation.
3. **Implementation.**
4. **Scripted gate, no tokens.** Format and content rules, run time, stale evidence, and
   scripted faults on the tests. The creator fixes or explains every point.
5. **Review.** Request of at most 40 lines: hash, spec, evidence paths, known limits. The
   reviewer reads the item, judges correctness first, runs own probes at what a script can't
   find, and gives all findings at once.
6. **Repair and round 2**, which looks at the changes and what they touch.
7. **Publish**, by script, only if the accepted hash equals the files.

## Verdicts

- One line, machine readable: `VERDICT: ACCEPT hash=<hash>` or `VERDICT: REVISE hash=<hash>`.
  A changed file makes it void.
- Findings are must-fix, should-fix or nit, each with place, failing scenario and expected
  result. The first two block. No finding without evidence.
- No invented findings to look thorough, and no acceptance to be agreeable. A good rebuttal
  is accepted. The same disagreement for three rounds goes to the coordinator.
- No verdict before the tests it depends on have ended.
- Reviewers share a list of lessons by topic. It is searched, not read in full. What comes up
  twice moves into the scripted gate or the creators' card.

## Pilot, then batches

Make about six items first. Measure tokens, hours and rounds per item, and what reviewers
still found. Continue if quality holds; otherwise repair the method, not the bar. Work in
batches of about the same size, and publish pull requests small enough to be read (about 20
items), each from the main branch and independent of the others.

## Keep the published set honest

- Rerun everything from a clean clone with a script and compare with the published results.
- When the rules get stricter, earlier acceptances don't count until the items are checked
  against the new rules.
- Say in the pull request how many items are accepted, in repair and unreviewed. Keep it a
  draft until all are accepted. Merging is up to the owner.

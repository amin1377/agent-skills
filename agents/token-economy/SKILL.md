---
name: token-economy
description: Find out where the tokens of an agent run went and cut them without cutting checks. Use when a multi-agent run hits usage limits, costs more than expected or is slow; when the user asks to reduce token usage or speed up agents; and before launching any run with several agents. Includes a script that measures real use from Claude Code transcripts.
---

# Token economy for agent runs

An agent pays for its whole conversation at every step. The bill is therefore mostly
**history**, not work, and two things decide it: how long the history is, and whether it is
still in the prompt cache.

Relative price per token, with uncached input as 1: cache read about 0.1, cache write about
1.25 (more for the one-hour cache), output about 5. Check current prices before quoting
money.

## 1. Measure first

```
python3 scripts/token_use.py ~/.claude/projects/<project folder> --since 2026-01-31T08:00
```

It prints, per model, weighted use split into cache read, cache write and output, what was
spent on reloading lost caches, how that depends on the pause before a step, and the most
expensive agents. Divide by finished items (designs, reviews, fixes) and not by agents.
Subagents and the main session can have different cache lifetimes, so look at them apart.

Then ask in this order: What was reloaded? Whose history is longest? What do agents read at
the start? How many rounds does an item take? What is done by an agent that a script could
do?

## 2. The fixes, largest first

In one campaign with ten writers and two reviewers, the first took 44% of all tokens.

1. **Never let the cache expire.** With a five-minute cache, a longer pause reloads the
   whole history at about twelve times the price. While waiting for jobs, make a call at
   least every four minutes. Break-even is roughly a dozen such calls, so beyond about 40
   minutes write the state down and end; a fresh agent continues when the jobs are done,
   and a plain script does the waiting.
2. **One task per agent.** Two tasks in one conversation make the second one pay for the
   first at every step. Start a fresh agent per item, with its state in a file.
3. **No more agents than the slowest stage can use.** Ten writers in front of two reviewers
   only fill a queue.
4. **One card per role.** Merge the rules that still apply into about a page. Instructions
   that grew by appending get read in full by every fresh agent.
5. **Restart coordinators from files**, not by resuming a long conversation.
6. **Scripts for everything without judgement**: waiting, reruns, hashes, format rules,
   status pages, simple fault injection.
7. **Fewer rounds.** Look at what reviews keep finding, and catch it earlier: check a short
   spec before the work, run a rule check before the review, give all findings in round 1,
   look at the changes in round 2.
8. **Small outputs.** Read a file once and in one go; print counts and first errors instead
   of logs; send independent tool calls together.

## 3. What not to cut

Independent reviews, their tests, the acceptance bar, and the model that gives the verdict.
Look at the numbers before touching any of them: if reviews still send a good part of the
work back with real problems, they pay for themselves.

## 4. Check a fix before rolling it out

Replay the rule on the recorded steps ("what if the history had been split here, or the
pause had been bridged?") and compare the total. Call the result an estimate. Measure again
after a day, with the same script and the same split by model, and report both.

Easy mistakes: classifying agents by words in their prompt instead of by model; comparing
different kinds of work as before and after; counting a message twice because its usage is
repeated on several transcript lines; leaving out the coordinator.

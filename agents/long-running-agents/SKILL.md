---
name: long-running-agents
description: Rules for work that is delegated to other agents or has to outlive the session - spawning subagents, headless coordinators, benchmark sweeps, builds, test loops, or any "babysit this" request. Covers the campaign directory, progress files that make every agent replaceable, tmux, a coordinator that survives usage limits, prompt hygiene and shared machines. Use even if the user only says "run this in the background", "kick off the sweep" or "make sure it goes on when I close my laptop".
---

# Long-running agents and jobs

Goal: anything can die (session, agent, machine load, usage limit) and the work goes on
from files, without redoing what is finished.

## 1. Campaign directory first

Create `~/agent_runs/<task>_<yyyy-mm-dd>/` before anything else:

| File | Holds |
|---|---|
| `MISSION.md` | the request, scope, decisions with dates, how to resume |
| `prompts/` | one short card per role; the newest decision wins and old text is removed |
| `progress/<role>.md` | state of each agent, one file per role, not per attempt |
| `status.log` | one timestamped line per event |
| `REPORT.md` | the result |

Repositories stay where they are. Session scratch folders and transcripts are not storage.

## 2. Jobs run in tmux, not in the session

Background tasks of a session die with it. Start long jobs with
`tmux new-session -d -s <name> "<cmd> 2>&1 | tee <log>"`, and give each a status file with
START and EXIT lines (exit code, time, hash of the inputs). Make runners resumable: skip
what is finished, redo what is partial.

- A job without an EXIT line, or killed from outside (rc 137, 143), proves nothing. It is
  neither a pass nor a failure.
- Tie every result to a hash of the files it ran on. Evidence for other files is stale.
- `ssh` inside a loop or here-document needs `-n`, or it swallows the rest of the script.

## 3. Every agent keeps a progress file

Create it before the first real step and update it after each one and before every wait:
task and prompt file; done, with evidence paths; findings in final form; running jobs and
what each must show; next steps in order. A replacement reads it and continues from
"next". If an agent stops early, check its running jobs before starting anything again.

Append to shared files instead of rewriting them. Use a lock (`flock`) for shared state
such as a JSON manifest, and replace such files atomically.

## 4. A coordinator that survives limits

```bash
tmux new-session -d -s coordinator 'cd <campaign dir>;
  while [ ! -f DONE ]; do
    claude -p "$(cat prompts/coordinator.md)" <permission flags> >> coordinator.log 2>&1
    [ -f DONE ] || sleep 900
  done'
```

- Start fresh from the files each time instead of resuming the old conversation: a resumed
  coordinator carries its whole history and gets more expensive with every restart. This
  only works if the state in `progress/coordinator.md` is current.
- `export CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, otherwise a headless run may stop
  waiting for its background agents.
- Permissions must be granted in advance: an allowlist scoped to the scripts it needs. Ask
  the user which mode they want. Never work around a denied permission.
- Two causes of quick exits look alike: a usage limit, which passes, and an expired login,
  which needs a person. Check the log.
- Provide a stop file and a clear end condition (`DONE`), so it doesn't run on for nothing.

## 5. Before launching

- Say how many agents of which model, what is heavy, and how tokens are kept down (see the
  `token-economy` skill).
- Decide what the user keeps for themselves (merging, publishing, deleting) and write it
  into `MISSION.md`.

## 6. Prompts for subagents

Goal and definition of done; absolute input paths; output file names; the progress file;
thread and job limits; what not to touch (other people's processes, the developer's build
directory, git unless asked); conclusions with evidence paths instead of file dumps.

## 7. Shared machines

Check load and free memory before submitting, size the job slots to what is left, and look
again after raising a limit. Low priority (`nice`) for bulk work. Keep both arms of a
runtime comparison on one machine. Stop only what you started.

## 8. Can the user switch off their computer?

Before saying yes, verify each part: it runs in tmux on a machine that stays on, its parent
is not this session, its instructions are in files, and a restart was seen to work. Then
name what would still stop it, such as a reboot or an expired login.

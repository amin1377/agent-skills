# Agent skills

Skills for coding agents: instructions, checklists and small tools that load when a task calls
for them. Each folder with a `SKILL.md` is one skill and works on its own.

## Skills

| Skill | Use it for |
|---|---|
| **agents** | |
| [long-running-agents](agents/long-running-agents/SKILL.md) | Work that outlives a session: campaign folders, progress files, tmux, restarts after usage limits |
| [token-economy](agents/token-economy/SKILL.md) | Find out where the tokens went and use fewer without cutting checks; includes a meter |
| [creator-reviewer-loop](agents/creator-reviewer-loop/SKILL.md) | Many items of high quality from creators and independent reviewers |
| **fpga** | |
| [vtr-debug](fpga/vtr-debug/SKILL.md) | Failed, slow or surprising VTR/VPR runs |
| [vtr-qor-ab](fpga/vtr-qor-ab/SKILL.md) | Fair comparison of quality and runtime between two VTR builds |
| [testbench-quality](fpga/testbench-quality/SKILL.md) | What a Verilog testbench really catches; includes single-fault testing |
| **git** | |
| [fork-upstream-sync](git/fork-upstream-sync/SKILL.md) | Update a long-lived fork and prove that none of its own changes were lost |
| **docs** | |
| [simple-slides](docs/simple-slides/SKILL.md) | Short, plain slide decks with editable figures |

## Install

```
./install.sh                     # link all skills into ~/.claude/skills
./install.sh vtr-debug           # only the named ones
SKILLS_DIR=/other/path ./install.sh
```

The installer makes links, so `git pull` updates the skills. It never replaces a skill that is
already there.

## Try the tools

```
python3 agents/token-economy/scripts/token_use.py ~/.claude/projects --since 2026-01-31T08:00

cd fpga/testbench-quality/example/sync_fifo
python3 ../../scripts/mutate.py --rtl sync_fifo.sv --tb tb_weak.sv      # 14 of 29 faults survive
python3 ../../scripts/mutate.py --rtl sync_fifo.sv --tb tb_strong.sv    # none survive
```

The tools need Python 3.9 or newer, and `mutate.py` needs Icarus Verilog. The slide renderer
(`docs/simple-slides/scripts/render.sh`) downloads and runs a LibreOffice AppImage if the
installed LibreOffice can't convert slides.

## Adding a skill

- One topic per skill, in the group where someone would look for it.
- The description in the header says what it does **and** when to use it.
- Write the lesson and not the story: symptom, cause, check, fix.
- General knowledge only. Facts about one company, customer, machine or unreleased product
  belong in a private companion skill.

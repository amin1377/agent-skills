---
name: fork-upstream-sync
description: Bring a long-lived fork up to date with its upstream without losing the fork's own changes - mirror branch, merge into the fork's main branch by pull request, conflict resolution, proof that nothing of the fork was lost, and submodule pins in a second fork that depends on the first. Use for "sync with upstream", "merge upstream into our branch", "bump the submodule" or "pull in the upstream fix".
---

# Syncing a fork with upstream

```
upstream ──▶ mirror branch (fork) ──PR──▶ main branch of the fork
                                               │ after the merge
                                               ▼
                            submodule pin in a dependent repository ──PR──▶
```

- The **mirror** (often `master`) is upstream plus nothing, or plus CI files only.
- The **fork branch** carries the fork's changes and changes only by pull request.
- A dependent repository pins only commits that are on the fork branch after the merge,
  never a commit of the sync branch.

Push, open and merge only as far as the user asked for.

## 1. Look before merging

```bash
git fetch origin && git fetch upstream
git log --oneline origin/master..upstream/master | wc -l
git merge-tree --write-tree --name-only origin/master upstream/master   # exit 0 = no conflict
```

Work from the remote refs in a scratch worktree; local branches lag behind. Before fixing
something that came from upstream, look whether upstream has fixed it already. Then the sync
is the fix.

## 2. Update the mirror

Fast-forward if possible: `git push origin upstream/master:master`. If the mirror has
commits of its own, merge in a worktree and check that `origin/master` is an ancestor before
pushing. Look at changes to CI files: new jobs may run on paid or missing runners.

## 3. Merge into the fork branch

```bash
git worktree add -b sync_upstream_<date> <dir> origin/<fork branch>
cd <dir> && git branch --unset-upstream
git merge --no-ff origin/master
git diff --name-only --diff-filter=U
```

Keep the fork's behaviour, adopt upstream's form:

- Upstream refactored: put the fork's logic on the new structure. Don't keep a parallel copy
  of the old code.
- A fix of the fork was accepted upstream in another form: take upstream's version, then
  check that the fork's other changes in that file survived.
- Both sides added independent blocks at the same place: keep both.

## 4. Prove that nothing was lost

For each file both sides changed, the difference between fork and upstream should be about
as large after the merge as before. Explain every other result.

```bash
OLD=<mirror before step 2>; B=$(git merge-base origin/<fork branch> origin/master)
for f in $(comm -12 <(git diff --name-only $B origin/master | sort) \
                    <(git diff --name-only $B origin/<fork branch> | sort)); do
  echo "$(git diff $OLD origin/<fork branch> -- $f | grep -c '^[-+][^-+]') -> \
$(git diff origin/master --cached -- $f | grep -c '^[-+][^-+]')  $f"
done
```

## 5. Build, test, pull request

Build in a directory of its own, and run the tests that cover the conflicted files plus a
spread of the rest. Count the passed tests; don't rely on the exit code. Compare warnings
only for files the sync changed. The pull request says what came in (range, notable
changes), each conflict and its resolution, the result of step 4, and what was tested.

## 6. Dependent repository

Wait for the merge, then sync it the same way. Move the pin in a commit of its own, and keep
the fork's URL in `.gitmodules`. Changed interfaces show up as build errors: port them in a
separate commit. Check whether file formats or schemas changed between the two pins, because
stored binary files may have to be regenerated.

Fresh worktrees don't share submodules. `git submodule update --init --reference <existing
clone> --dissociate <path>` avoids downloading them again. Remove worktrees after the merge.

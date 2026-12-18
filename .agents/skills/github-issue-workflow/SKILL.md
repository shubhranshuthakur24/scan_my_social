---
name: github-issue-workflow
description: >-
  Sequential, issue-driven Antigravity workflow for Scan My Social using GitHub
  Issues via gh CLI. Use when automatically or manually picking up an
  agent:ready GitHub issue, creating an isolated branch from main, running
  backend/frontend verification gates, reporting status, and opening a PR.
---

# Scan My Social — GitHub Issue Workflow

This skill defines the end-to-end sequential workflow for resolving GitHub Issues in `shubhranshuthakur24/scan_my_social`.

## 1. Integration & Repository Access

- **Issue Tracker**: GitHub Issues via `gh` CLI (`shubhranshuthakur24/scan_my_social`).
- **Git Transport**: SSH remote `origin` (`git@github.com:shubhranshuthakur24/scan_my_social.git`), base branch `main`.
- **Execution Mode**: **Sequential (1 issue per run)**. Never process multiple issues concurrently or in the same run.

## 2. Issue Label State Machine

| Label | Meaning | Transition |
| :--- | :--- | :--- |
| `agent:ready` | Approved for automatic Antigravity pickup | Removed when claimed |
| `agent:in-progress` | Global sequential lock; one issue actively being worked | Added on pickup; removed on PR open or block |
| `agent:pr-open` | Verified fix pushed and PR opened targeting `main` | Added when PR is created |
| `agent:blocked` | Halted safely; needs maintainer input or fix | Added on ambiguity, dirty tree, or persistent failure |

Create missing labels on first run if needed (`gh label create ...` or check `gh label list`).

## 3. Pre-Flight Guards (Before Claiming Any Issue)

1. **Verify GitHub CLI auth**:
   `gh auth status`
   If not authenticated, stop immediately and report that `gh auth login` is required.
2. **Enforce sequential lock**:
   `gh issue list --repo shubhranshuthakur24/scan_my_social --state open --label "agent:in-progress" --json number,title`
   If any issue is returned, **exit cleanly** without claiming a new issue.
3. **Verify clean workspace**:
   `git status --porcelain`
   If non-empty, **do not discard, commit, or stash user changes**. Stop cleanly and report that the working tree is dirty.
4. **Sync `main`**:
   `git fetch origin main && git checkout main && git pull --ff-only origin main`
   If `git pull --ff-only` fails, stop and report instead of forcing or resetting.

## 4. Sequential Issue Pickup

1. Query eligible issues (oldest first):
   ```bash
   gh issue list --repo shubhranshuthakur24/scan_my_social \
     --state open --label "agent:ready" \
     --json number,title,labels,createdAt,assignees \
     --limit 20
   ```
2. Filter out any issue that also has `agent:in-progress`, `agent:blocked`, or `agent:pr-open`.
3. Select the oldest remaining issue (`lowest number` / earliest `createdAt`). If none exist, exit cleanly with `"No agent:ready issues in queue."`
4. Read full context:
   `gh issue view <number> --repo shubhranshuthakur24/scan_my_social --comments`
5. **Claim the issue**:
   - Update labels:
     `gh issue edit <number> --remove-label "agent:ready" --add-label "agent:in-progress"`
   - Post pickup comment:
     ```bash
     gh issue comment <number> --body "Picked up by Antigravity sequential runner on branch \`<branch>\`. Starting investigation."
     ```

## 5. Branch Strategy

- Always branch from up-to-date `main`:
  `git checkout -b agent/issue-<number>-<kebab-slug>`
- `<kebab-slug>`: lowercase ASCII `[a-z0-9-]`, collapsed hyphens, total branch name <= 60 characters.
- Never commit to `main`, never force-push, never rebase shared history.

## 6. Implementation & Verification Gates

1. Inspect the codebase thoroughly and implement a minimal, clean fix/feature adhering to existing Laravel/Next.js conventions.
2. Add or update unit/feature tests covering the issue behavior whenever applicable.
3. Run the verification script:
   `./.agents/skills/github-issue-workflow/scripts/verify.sh`
   - **Backend changes** (`backend/`):
     - `cd backend && ./vendor/bin/pint --test` (if style fails, run `./vendor/bin/pint` once and re-run `--test`)
     - `cd backend && php artisan test`
   - **Frontend changes** (`frontend/`):
     - `cd frontend && npx tsc --noEmit`
     - `cd frontend && npm run lint`
     - `cd frontend && npm run build`
4. **Retry budget**: If any gate fails, attempt at most **2 targeted fix-and-reverify cycles**. Do not relax assertions, skip tests, or mock away failures.

## 7. Reporting & Safe Completion Behavior

### On All Verification Gates Passing
1. Stage and commit changes with a clear message referencing the issue:
   `git add -A && git commit -m "fix(#<number>): <concise summary>"`
2. Push branch to `origin`:
   `git push -u origin agent/issue-<number>-<kebab-slug>`
3. Open a Pull Request targeting `main`:
   ```bash
   gh pr create --base main --head "agent/issue-<number>-<kebab-slug>" \
     --title "<concise title> (#<number>)" \
     --body "$(cat <<'EOF'
   Closes #<number>

   ## Summary
   - <root cause and changes implemented>

   ## Verification
   - <exact commands run and observed pass counts>
   EOF
   )"
   ```
4. Update issue labels & comment:
   ```bash
   gh issue edit <number> --remove-label "agent:in-progress" --add-label "agent:pr-open"
   gh issue comment <number> --body "PR opened: <pr-url>. All verification gates passed; ready for maintainer review."
   ```
5. Switch back to `main` cleanly:
   `git checkout main`

### On Block or Unresolved Failure
1. Do **not** open a PR with failing checks. Do **not** force-push or `git reset --hard`.
2. If you have partial work on the `agent/issue-<number>-...` branch worth preserving for diagnostics, commit it cleanly (`WIP`) and push that branch only; otherwise leave `main` untouched and clean.
3. Update issue labels & comment:
   ```bash
   gh issue edit <number> --remove-label "agent:in-progress" --add-label "agent:blocked"
   gh issue comment <number> --body "Antigravity blocked on #<number>.
   - **Stage**: <pickup | implementation | verification>
   - **Reason**: <exact error or missing requirement>
   - **Branch**: <branch name or none>
   - **Next step**: <action needed from maintainer>"
   ```
4. Return the local workspace to `main` (`git checkout main` if clean) before exiting.

### Hard Safety Invariants
- **Never auto-merge** PRs (`gh pr merge` is forbidden).
- **Never close issues directly** (`gh issue close` is forbidden; merging the PR handles it).
- **Never process >1 issue** in one run.

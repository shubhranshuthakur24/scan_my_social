# Scan My Social — Antigravity Workspace Rules

This repository (`shubhranshuthakur24/scan_my_social`) uses an **issue-driven, sequential Antigravity workflow** backed by GitHub Issues (`gh` CLI) and Git over SSH.

## Repository Layout
- `backend/` — Laravel 12 API & Inertia backend (PHP 8.2+, PHPUnit, Laravel Pint).
- `frontend/` — Next.js 16 App Router frontend (React 19, TypeScript, Tailwind CSS v4, ESLint).

## Sequential Issue-Driven Guardrails
1. **Use the workflow skill**: For GitHub Issue pickup, processing, verification, and PR creation, follow [github-issue-workflow](.agents/skills/github-issue-workflow/SKILL.md).
2. **Sequential execution only**: Never work on more than one issue per run. Before claiming a new `agent:ready` issue, verify no open issue already carries `agent:in-progress`.
3. **Clean tree & `main` base**: Never branch off a dirty working tree or another feature branch. Automated issue branches must be created from an up-to-date `origin/main` using `agent/issue-<number>-<slug>`.
4. **Never touch protected branches or merge PRs**:
   - Never commit directly to `main`.
   - Never force-push (`git push --force` / `-f`).
   - Never merge PRs (`gh pr merge`) or close issues directly (`gh issue close`); open a PR referencing `Closes #<number>` and let a maintainer merge.
5. **Mandatory verification gates**:
   - Run `./.agents/skills/github-issue-workflow/scripts/verify.sh` before pushing or opening a PR.
   - Never skip, mock, or weaken failing tests or lint/type checks to make a gate pass.
6. **Safe failure handling**: If blocked (ambiguous requirements, dirty workspace, failing unrelated tests, or verification still failing after 2 fix attempts), switch the label from `agent:in-progress` to `agent:blocked`, post a clear diagnostic comment on the issue, and stop without opening a broken PR.

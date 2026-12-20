---
name: github
description: "Interact with GitHub using the `gh` CLI. Use `gh issue`, `gh pr`, `gh run`, and `gh api` for issues, PRs, CI runs, and advanced queries."
metadata:
  description_zh: "管理 GitHub Issues、PR 和 CI"
  description_en: "Manage GitHub issues, PRs, and CI runs"
  version: 1.0.0
  display_name: "github"
  display_name_en: "github"
  visibility: "public"
---

# GitHub Skill

Use the `gh` CLI to interact with GitHub. Always specify `--repo owner/repo` when not in a git directory, or use URLs directly.

## Prerequisites and boundaries

- Check the CLI and login state first: `gh --version`, `gh auth status`. If not logged in, ask the user to run `gh auth login` in their own terminal (interactive) — don't run it blind from the agent.
- This skill covers GitHub platform operations only; local commit / branch / rebase / conflict work belongs to `git-workflow`.
- Read-only queries (`pr view/checks`, `issue list`, `run view/list`) can be run directly; write operations (comment / merge / close / release / delete) change external state — confirm the user's intent first.
- When not inside a git directory, always pass `--repo owner/repo`; take owner/repo from `git remote -v`, don't guess.

## Failure and fallback

- `gh` not installed → tell the user to install GitHub CLI; if that's not possible, say the data is unavailable — don't fabricate results.
- 401/403/404 → check `gh auth status` and `git remote -v`: distinguish not-logged-in, missing permission, wrong repo name; don't retry a 403 as if it were a network glitch.
- `gh pr checks` exiting non-zero when checks fail or are pending is a normal signal, not a broken command; inspect `gh run view <run-id> --log-failed` for the failing steps.
- Truncated / paginated output → re-run with `--limit` or `--paginate`.

## Verification

- Queries: the output shows the target repo and expected fields (`--json ... --jq ...`).
- After a write: read back once with the matching `gh ... view` / `gh api` to confirm the state changed; if it failed, report stderr verbatim and don't silently retry.

## Pull Requests

Check CI status on a PR:
```bash
gh pr checks 55 --repo owner/repo
```

List recent workflow runs:
```bash
gh run list --repo owner/repo --limit 10
```

View a run and see which steps failed:
```bash
gh run view <run-id> --repo owner/repo
```

View logs for failed steps only:
```bash
gh run view <run-id> --repo owner/repo --log-failed
```

## API for Advanced Queries

The `gh api` command is useful for accessing data not available through other subcommands.

Get PR with specific fields:
```bash
gh api repos/owner/repo/pulls/55 --jq '.title, .state, .user.login'
```

## JSON Output

Most commands support `--json` for structured output.  You can use `--jq` to filter:

```bash
gh issue list --repo owner/repo --json number,title --jq '.[] | "\(.number): \(.title)"'
```

# aieos-adapter-github

AIEOS adapter that syncs frozen WDD work items to GitHub Issues.

## Quick Start

```bash
export GITHUB_TOKEN="ghp_your_token_here"
export GITHUB_REPO="owner/repo"

# Sync a frozen WDD to GitHub Issues
python -m src push path/to/12-wdd.md
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `python -m src push <wdd.md>` | Parse WDD, create/update GitHub Issues |
| `python -m src verify '<json>'` | Verify synced issues exist |
| `python -m src health` | Check GitHub API connectivity |

## Field Mapping

| WDD Field | GitHub Issue Field |
|-----------|--------------------|
| Item ID + Title | Issue title: `[WDD-XXX-NNN] Title` |
| Description | Issue body (top section) |
| Acceptance Criteria | Checklist in issue body (`- [ ] ...`) |
| Dependencies | Listed in issue body |
| Assignee Type | Label: `assignee:ai`, `assignee:human`, `assignee:either` |
| Complexity | Label: `size:S`, `size:M`, `size:L`, `size:XL` |
| Work Group | Milestone |

## Adapter Conformance

Implements the AIEOS adapter-conformance-spec interface:

- **push** — Parse frozen WDD, create/update GitHub Issues (idempotent)
- **verify** — Confirm each synced issue still exists
- **health** — Check GitHub API connectivity (`ok` / `degraded` / `down`)

## Running Tests

```bash
pip install -r requirements.txt
PYTHONPATH=. pytest tests/ -v
```

## License

MIT License. See [LICENSE](LICENSE).

# CLAUDE.md — aieos-adapter-github

## What This Project Is

**aieos-adapter-github** is the first executable AIEOS adapter (INT-002). It syncs frozen WDD (Work Design Document) work items from the AIEOS Engineering Execution Kit to GitHub Issues, implementing the adapter-conformance-spec interface (push/verify/health).

## How It Works

1. **Parse:** Read a frozen WDD Markdown file and extract work groups and work items
2. **Map:** Convert each work item to GitHub Issue fields (title, body, labels, milestone)
3. **Push:** Create or update GitHub Issues via the REST API (idempotent upsert by item ID)

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GITHUB_TOKEN` | Yes | GitHub personal access token with repo scope |
| `GITHUB_REPO` | Yes | Target repository in `owner/repo` format |

## Running tests

```bash
PYTHONPATH=. pytest tests/ -v
```

All tests use mocked GitHub API responses. No token or network access needed.

## CLI usage

```bash
# Sync a frozen WDD to GitHub Issues
python -m src push path/to/wdd.md

# Verify synced issues still exist
python -m src verify '{"WDD-XXX-001": 42, "WDD-XXX-002": 43}'

# Check GitHub API connectivity
python -m src health
```

## Project structure

```
src/
  config.py       # Environment variable configuration
  parser.py       # WDD Markdown parser
  mapping.py      # WDD-to-GitHub-Issue field mapping
  adapter.py      # Main adapter (push/verify/health)
  __main__.py     # CLI entry point
tests/
  conftest.py     # Shared fixtures (sample WDD content)
  test_parser.py  # Parser tests
  test_mapping.py # Mapping tests
  test_adapter.py # Adapter tests (mocked API)
```

## Commit message style

Follow conventional commits: `feat: <description>`, `fix: <description>`, `test: <description>`

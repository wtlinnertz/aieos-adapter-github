import os

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "")  # "owner/repo" format


def get_owner_repo() -> tuple[str, str]:
    """Split GITHUB_REPO into (owner, repo)."""
    parts = GITHUB_REPO.split("/")
    if len(parts) != 2:
        raise ValueError(f"GITHUB_REPO must be 'owner/repo', got: '{GITHUB_REPO}'")
    return parts[0], parts[1]

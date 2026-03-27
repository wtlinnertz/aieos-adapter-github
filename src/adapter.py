"""AIEOS GitHub Adapter — sync frozen WDD work items to GitHub Issues.

Implements adapter-conformance-spec: push/verify/health.
Binding: work-item-sync-github-issues.md.
"""

import time
from datetime import datetime, timezone

from .config import GITHUB_TOKEN
from .parser import parse_wdd
from .mapping import map_work_item


class GitHubWorkItemAdapter:
    """AIEOS adapter: syncs frozen WDD work items to GitHub Issues.

    Implements adapter-conformance-spec: push/verify/health.
    Binding: work-item-sync-github-issues.md.
    """

    def __init__(self, token: str = "", repo: str = ""):
        self._token = token or GITHUB_TOKEN
        self._repo = repo
        self._session = None  # Lazy init requests.Session

    def _get_session(self):
        """Create authenticated requests session."""
        if self._session is None:
            import requests
            self._session = requests.Session()
            self._session.headers.update({
                "Authorization": f"token {self._token}",
                "Accept": "application/vnd.github.v3+json",
            })
        return self._session

    def _api_url(self, path: str) -> str:
        """Build GitHub API URL."""
        return f"https://api.github.com/repos/{self._repo}/{path}"

    def push(self, wdd_path: str) -> dict:
        """Parse frozen WDD, create/update GitHub Issues.

        Returns:
            {
                "status": "success" | "partial" | "failure",
                "items_synced": int,
                "items_skipped": int,
                "external_ids": {item_id: issue_number},
                "milestones_created": [str],
                "audit_log": [dict],
            }
        """
        session = self._get_session()
        wdd = parse_wdd(wdd_path)

        result = {
            "status": "success",
            "items_synced": 0,
            "items_skipped": 0,
            "external_ids": {},
            "milestones_created": [],
            "audit_log": [],
        }

        # Step 1: Ensure milestones exist for each work group
        milestone_map = {}  # group_name -> milestone_number
        for group in wdd.work_groups:
            milestone_num = self._ensure_milestone(session, group.name)
            if milestone_num:
                milestone_map[group.name] = milestone_num
                result["milestones_created"].append(group.name)

        # Step 2: Sync each work item
        for item in wdd.work_items:
            start = time.monotonic()
            try:
                gh_issue = map_work_item(item)
                issue_num = self._upsert_issue(session, gh_issue, milestone_map)
                duration = (time.monotonic() - start) * 1000

                result["external_ids"][item.id] = issue_num
                result["items_synced"] += 1
                result["audit_log"].append({
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "artifact_id": item.id,
                    "external_id": str(issue_num),
                    "action": "push",
                    "result": "success",
                    "duration_ms": round(duration),
                    "error": None,
                })
            except Exception as e:
                duration = (time.monotonic() - start) * 1000
                result["items_skipped"] += 1
                result["audit_log"].append({
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "artifact_id": item.id,
                    "external_id": None,
                    "action": "push",
                    "result": "failure",
                    "duration_ms": round(duration),
                    "error": str(e),
                })

        if result["items_skipped"] > 0 and result["items_synced"] > 0:
            result["status"] = "partial"
        elif result["items_synced"] == 0:
            result["status"] = "failure"

        return result

    def _ensure_milestone(self, session, name: str) -> int | None:
        """Find or create a milestone by name. Returns milestone number."""
        # Search existing milestones
        resp = session.get(
            self._api_url("milestones"),
            params={"state": "all", "per_page": 100},
        )
        resp.raise_for_status()
        for ms in resp.json():
            if ms["title"] == name:
                return ms["number"]

        # Create new milestone
        resp = session.post(self._api_url("milestones"), json={"title": name})
        if resp.status_code == 201:
            return resp.json()["number"]
        return None

    def _upsert_issue(self, session, gh_issue, milestone_map: dict) -> int:
        """Find existing issue by title prefix, update or create."""
        # Extract item ID from title: [WDD-XXX-NNN]
        prefix = gh_issue.title.split("]")[0] + "]"

        # Search for existing issue
        query = f"repo:{self._repo} in:title {prefix}"
        resp = session.get(
            "https://api.github.com/search/issues",
            params={"q": query},
        )
        resp.raise_for_status()
        results = resp.json().get("items", [])

        # Ensure labels exist
        self._ensure_labels(session, gh_issue.labels)

        milestone_num = milestone_map.get(gh_issue.milestone)

        issue_data = {
            "title": gh_issue.title,
            "body": gh_issue.body,
            "labels": gh_issue.labels,
        }
        if milestone_num:
            issue_data["milestone"] = milestone_num

        if results:
            # Update existing issue
            issue_num = results[0]["number"]
            resp = session.patch(
                self._api_url(f"issues/{issue_num}"),
                json=issue_data,
            )
            resp.raise_for_status()
            return issue_num
        else:
            # Create new issue
            resp = session.post(self._api_url("issues"), json=issue_data)
            resp.raise_for_status()
            return resp.json()["number"]

    def _ensure_labels(self, session, labels: list[str]):
        """Create labels if they don't exist."""
        for label in labels:
            resp = session.get(self._api_url(f"labels/{label}"))
            if resp.status_code == 404:
                color = "ededed"
                if "assignee:" in label:
                    color = "0075ca"
                elif "size:" in label:
                    color = "d4c5f9"
                session.post(
                    self._api_url("labels"),
                    json={"name": label, "color": color},
                )

    def verify(self, external_ids: dict) -> dict:
        """Check each GitHub Issue exists.

        Args:
            external_ids: {item_id: issue_number}

        Returns:
            {"verified": int, "missing": int, "details": {item_id: "exists"|"missing"}}
        """
        session = self._get_session()
        result = {"verified": 0, "missing": 0, "details": {}}

        for item_id, issue_num in external_ids.items():
            resp = session.get(self._api_url(f"issues/{issue_num}"))
            if resp.status_code == 200:
                result["verified"] += 1
                result["details"][item_id] = "exists"
            else:
                result["missing"] += 1
                result["details"][item_id] = "missing"

        return result

    def health(self) -> str:
        """Check GitHub API connectivity.

        Returns: "ok" | "degraded" | "down"
        """
        if not self._token:
            return "down"
        try:
            session = self._get_session()
            resp = session.get(f"https://api.github.com/repos/{self._repo}")
            if resp.status_code == 200:
                return "ok"
            elif resp.status_code == 403:
                return "degraded"  # Rate limited
            else:
                return "down"
        except Exception:
            return "down"

"""Tests for GitHub adapter with mocked GitHub API."""

import json
from unittest.mock import MagicMock, patch, call

import pytest

from src.adapter import GitHubWorkItemAdapter


@pytest.fixture
def adapter():
    """Adapter with test token and repo."""
    return GitHubWorkItemAdapter(token="test-token", repo="owner/repo")


def _mock_response(status_code=200, json_data=None):
    """Create a mock requests response."""
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.raise_for_status = MagicMock()
    if status_code >= 400:
        resp.raise_for_status.side_effect = Exception(f"HTTP {status_code}")
    return resp


class TestHealth:
    def test_health_ok(self, adapter):
        """Mock 200 response returns 'ok'."""
        mock_session = MagicMock()
        mock_session.get.return_value = _mock_response(200)
        adapter._session = mock_session
        assert adapter.health() == "ok"

    def test_health_no_token(self):
        """Empty token returns 'down'."""
        adapter = GitHubWorkItemAdapter(token="", repo="owner/repo")
        assert adapter.health() == "down"

    def test_health_degraded(self, adapter):
        """403 response returns 'degraded'."""
        mock_session = MagicMock()
        mock_session.get.return_value = _mock_response(403)
        adapter._session = mock_session
        assert adapter.health() == "degraded"

    def test_health_down_on_error(self, adapter):
        """Network error returns 'down'."""
        mock_session = MagicMock()
        mock_session.get.side_effect = ConnectionError("timeout")
        adapter._session = mock_session
        assert adapter.health() == "down"


class TestPush:
    def test_push_creates_issues(self, adapter, sample_wdd_file):
        """Mock API returns 201 for each issue creation."""
        mock_session = MagicMock()

        # Milestones: empty list (none exist), then 201 for creation
        milestone_get_resp = _mock_response(200, [])
        milestone_post_resp = _mock_response(201, {"number": 1})

        # Search: no existing issues
        search_resp = _mock_response(200, {"items": []})

        # Labels: 404 (doesn't exist) then 201 (created)
        label_get_resp = _mock_response(404)
        label_post_resp = _mock_response(201)

        # Issue creation
        issue_counter = {"n": 0}

        def mock_post(url, json=None):
            if "milestones" in url:
                return milestone_post_resp
            elif "labels" in url:
                return label_post_resp
            elif "issues" in url:
                issue_counter["n"] += 1
                return _mock_response(201, {"number": issue_counter["n"]})
            return _mock_response(200)

        def mock_get(url, params=None):
            if "milestones" in url:
                return milestone_get_resp
            elif "search/issues" in url:
                return search_resp
            elif "labels/" in url:
                return label_get_resp
            return _mock_response(200)

        mock_session.get.side_effect = mock_get
        mock_session.post.side_effect = mock_post
        adapter._session = mock_session

        result = adapter.push(str(sample_wdd_file))

        assert result["status"] == "success"
        assert result["items_synced"] == 3
        assert result["items_skipped"] == 0
        assert len(result["external_ids"]) == 3

    def test_push_idempotent_updates(self, adapter, sample_wdd_file):
        """When search finds existing issue, adapter PATCHes instead of POSTing."""
        mock_session = MagicMock()

        milestone_get_resp = _mock_response(200, [{"title": "Core Implementation", "number": 1}])

        # Search finds existing issue
        search_resp = _mock_response(200, {"items": [{"number": 42}]})

        label_get_resp = _mock_response(200)  # Labels exist

        patch_resp = _mock_response(200, {"number": 42})

        def mock_get(url, params=None):
            if "milestones" in url:
                return milestone_get_resp
            elif "search/issues" in url:
                return search_resp
            elif "labels/" in url:
                return label_get_resp
            return _mock_response(200)

        mock_session.get.side_effect = mock_get
        mock_session.patch.return_value = patch_resp
        mock_session.post.return_value = _mock_response(201, {"number": 2})
        adapter._session = mock_session

        result = adapter.push(str(sample_wdd_file))

        # Verify PATCH was called (update, not create)
        assert mock_session.patch.called
        assert result["items_synced"] == 3

    def test_push_creates_milestones(self, adapter, sample_wdd_file):
        """Milestones are created when they don't exist."""
        mock_session = MagicMock()

        # No existing milestones
        milestone_get_resp = _mock_response(200, [])
        milestone_post_resp = _mock_response(201, {"number": 1})

        search_resp = _mock_response(200, {"items": []})
        label_get_resp = _mock_response(404)
        label_post_resp = _mock_response(201)
        issue_resp = _mock_response(201, {"number": 1})

        def mock_get(url, params=None):
            if "milestones" in url:
                return milestone_get_resp
            elif "search/issues" in url:
                return search_resp
            elif "labels/" in url:
                return label_get_resp
            return _mock_response(200)

        def mock_post(url, json=None):
            if "milestones" in url:
                return milestone_post_resp
            elif "labels" in url:
                return label_post_resp
            elif "issues" in url:
                return issue_resp
            return _mock_response(200)

        mock_session.get.side_effect = mock_get
        mock_session.post.side_effect = mock_post
        adapter._session = mock_session

        result = adapter.push(str(sample_wdd_file))

        assert len(result["milestones_created"]) == 2

    def test_push_audit_log(self, adapter, sample_wdd_file):
        """Every push produces audit log entries with 7 required fields."""
        mock_session = MagicMock()

        milestone_get_resp = _mock_response(200, [])
        milestone_post_resp = _mock_response(201, {"number": 1})
        search_resp = _mock_response(200, {"items": []})
        label_get_resp = _mock_response(404)
        label_post_resp = _mock_response(201)
        issue_resp = _mock_response(201, {"number": 1})

        def mock_get(url, params=None):
            if "milestones" in url:
                return milestone_get_resp
            elif "search/issues" in url:
                return search_resp
            elif "labels/" in url:
                return label_get_resp
            return _mock_response(200)

        def mock_post(url, json=None):
            if "milestones" in url:
                return milestone_post_resp
            elif "labels" in url:
                return label_post_resp
            elif "issues" in url:
                return issue_resp
            return _mock_response(200)

        mock_session.get.side_effect = mock_get
        mock_session.post.side_effect = mock_post
        adapter._session = mock_session

        result = adapter.push(str(sample_wdd_file))

        required_fields = {
            "timestamp", "artifact_id", "external_id",
            "action", "result", "duration_ms", "error",
        }
        assert len(result["audit_log"]) == 3
        for entry in result["audit_log"]:
            assert required_fields.issubset(entry.keys())
            assert entry["action"] == "push"
            assert entry["result"] == "success"
            assert isinstance(entry["duration_ms"], int)


class TestVerify:
    def test_verify_existing(self, adapter):
        """Mock 200 for each issue marks all as verified."""
        mock_session = MagicMock()
        mock_session.get.return_value = _mock_response(200)
        adapter._session = mock_session

        result = adapter.verify({"WDD-TEST-001": 1, "WDD-TEST-002": 2})

        assert result["verified"] == 2
        assert result["missing"] == 0
        assert result["details"]["WDD-TEST-001"] == "exists"

    def test_verify_missing(self, adapter):
        """Mock 404 marks issues as missing."""
        mock_session = MagicMock()
        mock_session.get.return_value = _mock_response(404)
        adapter._session = mock_session

        result = adapter.verify({"WDD-TEST-001": 999})

        assert result["verified"] == 0
        assert result["missing"] == 1
        assert result["details"]["WDD-TEST-001"] == "missing"

"""Tests for WDD-to-GitHub field mapping."""

from src.parser import WorkItem
from src.mapping import map_work_item


def _make_item(**overrides) -> WorkItem:
    """Create a WorkItem with sensible defaults."""
    defaults = {
        "id": "WDD-TEST-001",
        "title": "Implement Search API",
        "description": "Build the REST API endpoint for full-text search.",
        "assignee_type": "AI",
        "acceptance_criteria": [
            "Search endpoint accepts keyword query parameter",
            "Results include relevance score",
        ],
        "complexity": "M",
        "dependencies": [],
        "work_group": "Core Implementation",
    }
    defaults.update(overrides)
    return WorkItem(**defaults)


def test_title_format():
    """Title follows [ITEM_ID] Title format."""
    item = _make_item()
    issue = map_work_item(item)
    assert issue.title == "[WDD-TEST-001] Implement Search API"


def test_body_contains_source():
    """Body starts with source reference."""
    item = _make_item()
    issue = map_work_item(item)
    assert issue.body.startswith("**Source:** WDD-TEST-001")


def test_body_contains_acceptance_criteria():
    """Body has checklist items for acceptance criteria."""
    item = _make_item()
    issue = map_work_item(item)
    assert "- [ ] Search endpoint accepts keyword query parameter" in issue.body
    assert "- [ ] Results include relevance score" in issue.body


def test_body_contains_dependencies():
    """Body has dependency references when present."""
    item = _make_item(dependencies=["WDD-TEST-002", "WDD-TEST-003"])
    issue = map_work_item(item)
    assert "## Dependencies" in issue.body
    assert "- Depends on: `WDD-TEST-002`" in issue.body
    assert "- Depends on: `WDD-TEST-003`" in issue.body


def test_body_no_dependencies_section_when_empty():
    """No Dependencies section when there are no dependencies."""
    item = _make_item(dependencies=[])
    issue = map_work_item(item)
    assert "## Dependencies" not in issue.body


def test_labels_assignee():
    """Correct assignee label for AI items."""
    assert "assignee:ai" in map_work_item(_make_item(assignee_type="AI")).labels
    assert "assignee:human" in map_work_item(_make_item(assignee_type="Human")).labels
    assert "assignee:either" in map_work_item(_make_item(assignee_type="Either")).labels


def test_labels_size():
    """Correct size label for each complexity."""
    assert "size:M" in map_work_item(_make_item(complexity="M")).labels
    assert "size:S" in map_work_item(_make_item(complexity="S")).labels
    assert "size:L" in map_work_item(_make_item(complexity="L")).labels
    assert "size:XL" in map_work_item(_make_item(complexity="XL")).labels


def test_milestone_from_work_group():
    """Milestone is set to work group name."""
    item = _make_item(work_group="Core Implementation")
    issue = map_work_item(item)
    assert issue.milestone == "Core Implementation"

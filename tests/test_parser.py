"""Tests for WDD Markdown parser."""

from src.parser import parse_wdd


def test_parse_metadata(sample_wdd_file):
    """Extracts WDD-TEST-001, TEST initiative, frozen date."""
    doc = parse_wdd(str(sample_wdd_file))
    assert doc.artifact_id == "WDD-TEST-001"
    assert doc.initiative == "TEST"
    assert doc.frozen_date == "2026-03-27"


def test_parse_work_groups(sample_wdd_file):
    """Finds 2 work groups with correct names."""
    doc = parse_wdd(str(sample_wdd_file))
    assert len(doc.work_groups) == 2
    assert doc.work_groups[0].name == "Core Implementation"
    assert doc.work_groups[1].name == "Quality & Ops"


def test_parse_work_items(sample_wdd_file):
    """Finds 3 items with correct IDs."""
    doc = parse_wdd(str(sample_wdd_file))
    assert len(doc.work_items) == 3
    ids = [item.id for item in doc.work_items]
    assert ids == ["WDD-TEST-001", "WDD-TEST-002", "WDD-TEST-003"]


def test_parse_assignee_type(sample_wdd_file):
    """AI, AI, Human correctly extracted."""
    doc = parse_wdd(str(sample_wdd_file))
    types = [item.assignee_type for item in doc.work_items]
    assert types == ["AI", "AI", "Human"]


def test_parse_acceptance_criteria(sample_wdd_file):
    """Correct number of criteria per item."""
    doc = parse_wdd(str(sample_wdd_file))
    assert len(doc.work_items[0].acceptance_criteria) == 3
    assert len(doc.work_items[1].acceptance_criteria) == 3
    assert len(doc.work_items[2].acceptance_criteria) == 2


def test_parse_complexity(sample_wdd_file):
    """M, L, S correctly extracted."""
    doc = parse_wdd(str(sample_wdd_file))
    complexities = [item.complexity for item in doc.work_items]
    assert complexities == ["M", "L", "S"]


def test_parse_dependencies(sample_wdd_file):
    """WDD-TEST-002 depends on WDD-TEST-001; WDD-TEST-003 depends on both."""
    doc = parse_wdd(str(sample_wdd_file))
    assert doc.work_items[0].dependencies == []
    assert doc.work_items[1].dependencies == ["WDD-TEST-001"]
    assert doc.work_items[2].dependencies == ["WDD-TEST-001", "WDD-TEST-002"]


def test_parse_item_group_association(sample_wdd_file):
    """Items correctly associated with their work groups."""
    doc = parse_wdd(str(sample_wdd_file))
    assert doc.work_items[0].work_group == "Core Implementation"
    assert doc.work_items[1].work_group == "Core Implementation"
    assert doc.work_items[2].work_group == "Quality & Ops"

    # Work group item lists match
    assert "WDD-TEST-001" in doc.work_groups[0].items
    assert "WDD-TEST-002" in doc.work_groups[0].items
    assert "WDD-TEST-003" in doc.work_groups[1].items

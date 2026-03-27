import pytest

SAMPLE_WDD = """# WDD — Work Decomposition Document

## 0. Document Control

- WDD ID: WDD-TEST-001
- Initiative: TEST
- Date: 2026-03-27
- Status: Frozen
- Frozen Date: 2026-03-27

## 1. Work Groups

### Work Group 1: Core Implementation

**Business Capability:** Implement the core search functionality

#### WDD-TEST-001 — Implement Search API

**Description:** Build the REST API endpoint for full-text search.

**Assignee Type:** AI

**Acceptance Criteria:**
- Search endpoint accepts keyword query parameter
- Results include relevance score
- Pagination supported via offset/limit

**Complexity:** M

**Dependencies:** None

#### WDD-TEST-002 — Implement Index Sync

**Description:** Build the async index synchronization service.

**Assignee Type:** AI

**Acceptance Criteria:**
- Detects changes in primary datastore
- Updates search index within 60 seconds
- Handles sync failures gracefully

**Complexity:** L

**Dependencies:** WDD-TEST-001

### Work Group 2: Quality & Ops

**Business Capability:** Ensure operational readiness

#### WDD-TEST-003 — Add Monitoring

**Description:** Add observability for search operations.

**Assignee Type:** Human

**Acceptance Criteria:**
- Search latency metrics emitted
- Error rate alerting configured

**Complexity:** S

**Dependencies:** WDD-TEST-001, WDD-TEST-002
"""


@pytest.fixture
def sample_wdd_content():
    return SAMPLE_WDD


@pytest.fixture
def sample_wdd_file(tmp_path, sample_wdd_content):
    wdd_file = tmp_path / "wdd.md"
    wdd_file.write_text(sample_wdd_content)
    return wdd_file

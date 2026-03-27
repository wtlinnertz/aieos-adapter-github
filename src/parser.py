"""Parse a frozen WDD Markdown file into structured work items.

Handles both formats:
- Work groups containing work items (groups as ### headings, items as ####)
- Work items at top level (## 2. Work Items) with separate work groups (## 3. Work Groups)
"""

import re
from dataclasses import dataclass, field


@dataclass
class WorkItem:
    id: str                      # e.g., "WDD-CONSOLE-001"
    title: str
    description: str
    assignee_type: str           # "AI", "Human", "Either"
    acceptance_criteria: list[str]
    complexity: str              # "S", "M", "L", "XL"
    dependencies: list[str]      # Other item IDs
    work_group: str              # Group name


@dataclass
class WorkGroup:
    name: str
    business_capability: str
    items: list[str] = field(default_factory=list)  # Item IDs


@dataclass
class WDDDocument:
    artifact_id: str
    initiative: str
    frozen_date: str
    work_groups: list[WorkGroup]
    work_items: list[WorkItem]


def _extract_metadata(text: str) -> tuple[str, str, str]:
    """Extract artifact ID, initiative, and frozen date from document control."""
    artifact_id = ""
    initiative = ""
    frozen_date = ""

    # WDD ID
    m = re.search(r"WDD\s+ID:\s*(\S+)", text)
    if m:
        artifact_id = m.group(1)

    # Initiative
    m = re.search(r"Initiative:\s*(.+)", text)
    if m:
        initiative = m.group(1).strip()

    # Frozen Date (try explicit field first, then fall back to Date)
    m = re.search(r"Frozen\s+Date:\s*(.+)", text)
    if m:
        frozen_date = m.group(1).strip()
    else:
        m = re.search(r"Date:\s*(.+)", text)
        if m:
            frozen_date = m.group(1).strip()

    return artifact_id, initiative, frozen_date


def _normalize_assignee(raw: str) -> str:
    """Normalize assignee type to AI/Human/Either."""
    raw_lower = raw.strip().lower()
    if "ai" in raw_lower:
        return "AI"
    elif "human" in raw_lower:
        return "Human"
    elif "either" in raw_lower:
        return "Either"
    return raw.strip()


def _extract_complexity(raw: str) -> str:
    """Extract complexity letter from a complexity line (may include justification)."""
    raw = raw.strip()
    m = re.match(r"(XL|L|M|S)\b", raw)
    if m:
        return m.group(1)
    return raw


def _parse_items_from_sections(text: str) -> list[dict]:
    """Parse work items from text, finding each item by its heading pattern."""
    items = []

    # Match headings like:
    # ### WDD-XXX-NNN — Title
    # #### WDD-XXX-NNN: Title
    # ### WDD-XXX-NNN: Title
    item_pattern = re.compile(
        r"^(#{2,4})\s+(WDD-[\w]+-\d{3})\s*[:\u2014\u2013—-]+\s*(.+)$",
        re.MULTILINE,
    )

    matches = list(item_pattern.finditer(text))
    if not matches:
        return items

    for i, match in enumerate(matches):
        item_id = match.group(2)
        title = match.group(3).strip()

        # Get the section text (until next item or end)
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        section = text[start:end]

        # Description: Intent section or Description field
        description = ""
        m = re.search(r"\*\*Description:\*\*\s*(.+?)(?:\n\n|\n\*\*)", section, re.DOTALL)
        if m:
            description = m.group(1).strip()
        else:
            m = re.search(r"####?\s*Intent.*?\n(.+?)(?:\n####|\n\*\*|\Z)", section, re.DOTALL)
            if m:
                description = m.group(1).strip()

        # Assignee type
        assignee = "Either"
        m = re.search(r"Assignee\s+Type:\s*(.+)", section)
        if m:
            assignee = _normalize_assignee(m.group(1))

        # Acceptance criteria
        criteria = []
        ac_section = re.search(
            r"\*\*Acceptance\s+Criteria[:\*]*\*?\*?\s*\n(.*?)(?:\n\*\*|\n#{2,4}\s|\Z)",
            section,
            re.DOTALL,
        )
        if not ac_section:
            ac_section = re.search(
                r"####?\s*Acceptance\s+Criteria.*?\n(.*?)(?:\n####|\n---|\Z)",
                section,
                re.DOTALL,
            )
        if ac_section:
            for line in ac_section.group(1).strip().splitlines():
                line = line.strip()
                if line.startswith("- ") and not line.lower().startswith("- failure"):
                    criteria.append(line[2:].strip())

        # Complexity
        complexity = "M"
        m = re.search(r"Complexity(?:\s+Estimate)?:\*{0,2}\s*(.+)", section)
        if m:
            complexity = _extract_complexity(m.group(1))

        # Dependencies
        dependencies = []
        dep_section = re.search(
            r"\*\*Dependencies:\*\*\s*(.+?)(?:\n\*\*|\n#{2,4}\s|\Z)",
            section,
            re.DOTALL,
        )
        if not dep_section:
            dep_section = re.search(
                r"####?\s*Dependencies.*?\n(.*?)(?:\n####|\n---|\Z)",
                section,
                re.DOTALL,
            )
        if dep_section:
            dep_text = dep_section.group(1).strip()
            if dep_text.lower() not in ("none", "none."):
                dep_ids = re.findall(r"(WDD-[\w]+-\d{3})", dep_text)
                dependencies = dep_ids

        items.append({
            "id": item_id,
            "title": title,
            "description": description,
            "assignee_type": assignee,
            "acceptance_criteria": criteria,
            "complexity": complexity,
            "dependencies": dependencies,
            "_pos": match.start(),  # position in source text for group association
        })

    return items


def parse_wdd(file_path: str) -> WDDDocument:
    """Parse a frozen WDD Markdown file into structured data."""
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()

    artifact_id, initiative, frozen_date = _extract_metadata(text)

    # Parse work items
    raw_items = _parse_items_from_sections(text)

    # Parse work groups — two formats supported:
    # Format A: Work groups as ### headings containing #### work items
    # Format B: Separate ## 3. Work Groups section listing groups

    work_groups: list[WorkGroup] = []
    work_items: list[WorkItem] = []

    # Try Format A: look for "Work Group N:" pattern headings
    group_pattern = re.compile(
        r"^###\s+Work\s+Group\s+\d+:\s*(.+)$",
        re.MULTILINE,
    )
    group_matches = list(group_pattern.finditer(text))

    if group_matches:
        # Format A: groups contain items
        for i, gm in enumerate(group_matches):
            group_name = gm.group(1).strip()
            g_start = gm.end()
            g_end = group_matches[i + 1].start() if i + 1 < len(group_matches) else len(text)
            group_text = text[g_start:g_end]

            # Extract business capability
            biz_cap = ""
            m = re.search(r"\*\*Business\s+Capability:\*\*\s*(.+)", group_text)
            if m:
                biz_cap = m.group(1).strip()

            # Find which items belong to this group by position in source text
            group_item_ids = []
            for item in raw_items:
                item_pos = item.get("_pos", 0)
                if g_start <= item_pos < g_end:
                    group_item_ids.append(item["id"])

            work_groups.append(WorkGroup(
                name=group_name,
                business_capability=biz_cap,
                items=group_item_ids,
            ))

        # Associate each item with its group
        item_to_group = {}
        for wg in work_groups:
            for item_id in wg.items:
                item_to_group[item_id] = wg.name

        for raw in raw_items:
            work_items.append(WorkItem(
                id=raw["id"],
                title=raw["title"],
                description=raw["description"],
                assignee_type=raw["assignee_type"],
                acceptance_criteria=raw["acceptance_criteria"],
                complexity=raw["complexity"],
                dependencies=raw["dependencies"],
                work_group=item_to_group.get(raw["id"], ""),
            ))
    else:
        # Format B: items at top level, groups listed separately
        # Try to find work groups section
        wg_section = re.search(r"##\s+3\.\s+Work\s+Groups.*?\n(.*)", text, re.DOTALL)
        if wg_section:
            wg_text = wg_section.group(1)
            wg_blocks = re.finditer(
                r"###\s+Work\s+Group\s*\n.*?Group\s+Name:\s*(.+?)$.*?Business\s+Capability:\s*(.+?)$.*?Items:\s*(.+?)(?:\n###|\Z)",
                wg_text,
                re.MULTILINE | re.DOTALL,
            )
            for wb in wg_blocks:
                name = wb.group(1).strip()
                biz_cap = wb.group(2).strip()
                item_ids = re.findall(r"(WDD-[\w-]+\d{3})", wb.group(3))
                work_groups.append(WorkGroup(name=name, business_capability=biz_cap, items=item_ids))

        # Build item-to-group mapping
        item_to_group = {}
        for wg in work_groups:
            for item_id in wg.items:
                item_to_group[item_id] = wg.name

        for raw in raw_items:
            work_items.append(WorkItem(
                id=raw["id"],
                title=raw["title"],
                description=raw["description"],
                assignee_type=raw["assignee_type"],
                acceptance_criteria=raw["acceptance_criteria"],
                complexity=raw["complexity"],
                dependencies=raw["dependencies"],
                work_group=item_to_group.get(raw["id"], ""),
            ))

    return WDDDocument(
        artifact_id=artifact_id,
        initiative=initiative,
        frozen_date=frozen_date,
        work_groups=work_groups,
        work_items=work_items,
    )

"""Map WDD data to GitHub Issues fields per the binding spec."""

from dataclasses import dataclass, field
from .parser import WorkItem


@dataclass
class GitHubIssue:
    title: str           # "[WDD-XXX-NNN] Item Title"
    body: str            # Description + acceptance criteria checklist + dependencies
    labels: list[str] = field(default_factory=list)
    milestone: str = ""  # Work group name


def map_work_item(item: WorkItem) -> GitHubIssue:
    """Map a WDD work item to a GitHub Issue."""
    # Title: [ITEM_ID] title
    title = f"[{item.id}] {item.title}"

    # Body: source reference + description + acceptance criteria + dependencies
    body_parts = [
        f"**Source:** {item.id}",
        "",
        item.description,
        "",
        "## Acceptance Criteria",
        "",
    ]
    for criterion in item.acceptance_criteria:
        body_parts.append(f"- [ ] {criterion}")

    if item.dependencies:
        body_parts.append("")
        body_parts.append("## Dependencies")
        body_parts.append("")
        for dep in item.dependencies:
            body_parts.append(f"- Depends on: `{dep}`")

    body = "\n".join(body_parts)

    # Labels
    labels = []
    assignee_map = {
        "AI": "assignee:ai",
        "Human": "assignee:human",
        "Either": "assignee:either",
    }
    labels.append(assignee_map.get(item.assignee_type, "assignee:either"))

    size_map = {"S": "size:S", "M": "size:M", "L": "size:L", "XL": "size:XL"}
    if item.complexity in size_map:
        labels.append(size_map[item.complexity])

    return GitHubIssue(
        title=title,
        body=body,
        labels=labels,
        milestone=item.work_group,
    )

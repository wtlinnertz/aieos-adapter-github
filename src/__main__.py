"""AIEOS GitHub Adapter — sync WDD work items to GitHub Issues.

Usage:
    python -m src push path/to/wdd.md
    python -m src verify '{"WDD-XXX-001": 42}'
    python -m src health
"""

import argparse
import json
import sys

from .adapter import GitHubWorkItemAdapter


def main():
    parser = argparse.ArgumentParser(
        description="Sync AIEOS WDD work items to GitHub Issues",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    push_parser = subparsers.add_parser("push", help="Sync WDD to GitHub Issues")
    push_parser.add_argument("wdd_path", help="Path to frozen WDD file")

    verify_parser = subparsers.add_parser("verify", help="Verify synced issues exist")
    verify_parser.add_argument(
        "external_ids",
        help="JSON map of item_id to issue_number",
    )

    subparsers.add_parser("health", help="Check GitHub API connectivity")

    args = parser.parse_args()
    adapter = GitHubWorkItemAdapter()

    if args.command == "push":
        result = adapter.push(args.wdd_path)
        print(json.dumps(result, indent=2))
        if result["status"] == "failure":
            sys.exit(1)

    elif args.command == "verify":
        ids = json.loads(args.external_ids)
        result = adapter.verify(ids)
        print(json.dumps(result, indent=2))

    elif args.command == "health":
        status = adapter.health()
        print(f"GitHub API: {status}")
        if status == "down":
            sys.exit(1)


if __name__ == "__main__":
    main()

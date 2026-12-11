import re
from pathlib import Path

WORKFLOWS = sorted((Path(__file__).resolve().parents[2] / ".github" / "workflows").glob("*.yml"))


def test_third_party_actions_are_pinned_to_a_commit() -> None:
    for workflow in WORKFLOWS:
        for action in re.findall(r"uses:\s*([^\s#]+)", workflow.read_text()):
            if action.startswith("./"):
                continue
            assert re.search(r"@[0-9a-f]{40}$", action), f"{workflow.name}: {action}"


def test_cdk_cli_version_is_pinned() -> None:
    for workflow in WORKFLOWS:
        for call in re.findall(r"npx --yes (\S+)", workflow.read_text()):
            assert re.fullmatch(r"aws-cdk@\d+\.\d+\.\d+", call), f"{workflow.name}: {call}"

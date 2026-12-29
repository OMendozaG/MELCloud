"""Compare only official MELCloud with the imported Core tree. Read-only."""

from datetime import UTC, datetime
import json
from pathlib import Path
import subprocess
from urllib.request import Request, urlopen

REPO = "https://api.github.com/repos/home-assistant/core"
PATH = "homeassistant/components/melcloud"
BASE = "7c28e8e8dce6bf98d904d6629af4703df8d3170b"


def get(path):
    req = Request(REPO + path, headers={"User-Agent": "MELCloud-upstream-review"})
    with urlopen(req, timeout=25) as response:
        return json.load(response)


def main():
    root = Path(__file__).resolve().parents[1]
    tree = subprocess.check_output(
        ["git", "ls-tree", "-r", BASE + ":custom_components/melcloud"],
        cwd=root,
        text=True,
    )
    original = {
        line.split("\t")[1]: line.split("\t")[0].split()[2]
        for line in tree.splitlines()
    }
    stable = get("/releases/latest")["tag_name"]
    for ref in [stable, "dev"]:
        sha = get(f"/commits/{ref}")["sha"]
        current = {
            item["name"]: item["sha"] for item in get(f"/contents/{PATH}?ref={sha}")
        }
        touched = sorted(
            k
            for k in current.keys() | original.keys()
            if current.get(k) != original.get(k)
        )
        print(ref, sha, "Changed vs initial import:", touched)
        for folder in (PATH, "tests/components/melcloud"):
            last = get(f"/commits?sha={sha}&path={folder}&per_page=1")[0]
            print(folder, last["sha"], last["commit"]["message"].splitlines()[0])
        print(f"https://github.com/home-assistant/core/commits/{sha}/{PATH}")
    print("Completed", datetime.now(UTC).isoformat())


if __name__ == "__main__":
    main()

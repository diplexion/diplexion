import json
import re
import subprocess
from pathlib import Path

README = Path(__file__).resolve().parents[1] / "README.md"
WEEKS = 13
BARS = "▁▂▃▄▅▆▇█"
QUERY = """
query {
  user(login: "diplexion") {
    contributionsCollection {
      contributionCalendar {
        weeks {
          contributionDays { contributionCount }
        }
      }
    }
  }
}
"""


def weekly_counts():
    response = subprocess.check_output(["gh", "api", "graphql", "-f", f"query={QUERY}"])
    result = json.loads(response)
    if result.get("errors"):
        raise RuntimeError("GitHub returned an incomplete calendar")
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"][-WEEKS:]
    if len(weeks) != WEEKS or any(not week["contributionDays"] for week in weeks):
        raise ValueError("Missing weeks in GitHub contribution calendar")
    return [
        sum(day["contributionCount"] for day in week["contributionDays"])
        for week in weeks
    ]


def sparkline(counts):
    peak = max(counts)
    return "".join(
        BARS[(count * len(BARS) - 1) // peak] if count else "·"
        for count in counts
    )


def update_readme(counts):
    original = README.read_text(encoding="utf-8")
    updated, matches = re.subn(
        r'^    val activity = .*\n    val contributions = .*$',
        f'    val activity = "{sparkline(counts)}"\n'
        f'    val contributions = {sum(counts)} // last {WEEKS} weeks',
        original,
        flags=re.MULTILINE,
    )
    if matches != 1:
        raise ValueError("Expected one activity block in README.md")
    if updated != original:
        README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    update_readme(weekly_counts())

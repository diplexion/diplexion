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


def activity_stats():
    response = subprocess.check_output(["gh", "api", "graphql", "-f", f"query={QUERY}"])
    result = json.loads(response)
    if result.get("errors"):
        raise RuntimeError("GitHub returned an incomplete calendar")
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [
        [day["contributionCount"] for day in week["contributionDays"]]
        for week in calendar["weeks"]
    ]
    recent_weeks = weeks[-WEEKS:]
    if len(recent_weeks) != WEEKS or not all(recent_weeks):
        raise ValueError("Missing weeks in GitHub contribution calendar")
    counts = [sum(week) for week in recent_weeks]
    return counts, current_streak([count for week in weeks for count in week])


def current_streak(counts):
    streak = 0
    for offset, count in enumerate(reversed(counts)):
        if count == 0:
            if offset == 0: 
                continue
            break
        streak += 1
    return streak


def sparkline(counts):
    peak = max(counts)
    return "".join(
        BARS[(count * len(BARS) - 1) // peak] if count else "·"
        for count in counts
    )


def update_readme(counts, streak):
    original = README.read_text(encoding="utf-8")
    updated, matches = re.subn(
        r'^    val activity = .*\n    val contributions = .*(?:\n    val streak = .*)?$',
        f'    val activity = "{sparkline(counts)}"\n'
        f'    val contributions = {sum(counts)}\n'
        f'    val streak = {streak}',
        original,
        flags=re.MULTILINE,
    )
    if matches != 1:
        raise ValueError("Expected one activity block in README.md")
    if updated != original:
        README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    update_readme(*activity_stats())

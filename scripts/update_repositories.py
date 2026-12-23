
"""Automatically refresh public repositories in README.md."""

import html
import os
import re
from pathlib import Path
from urllib.parse import quote, urlencode
from update_stats import request

ROOT = Path(__file__).resolve().parents[1]

USER = os.getenv("PROFILE_USER", "kinley-tenzin")

START = "<!-- REPOSITORIES_START -->"
END = "<!-- REPOSITORIES_END -->"

ANCHOR = '<img src="assets/process.svg"'


# Fetch recently updated public repositories
def get_repositories():

    repos = []

    for page in range(1, 101):

        params = urlencode(
            dict(
                type="owner",
                sort="pushed",
                direction="desc",
                per_page=100,
                page=page,
            )
        )

        batch = request(
            f"https://api.github.com/users/"
            f"{quote(USER, safe='')}/repos?{params}"
        )

        if not isinstance(batch, list):
            raise ValueError("Unexpected GitHub response")

        repos.extend(
            r for r in batch
            if not r.get("private")
            and not r.get("fork")
            and not r.get("archived")
            and r.get("name", "").lower() != USER.lower()
        )

        if len(repos) >= 6 or len(batch) < 100:
            return repos[:6]

    return repos[:6]


# Escape Markdown special characters
def md(value):

    text = " ".join(str(value or "").split())

    return re.sub(
        r"([\\`*_{}\[\]()#!|])",
        r"\\\1",
        html.escape(text, quote=False),
    )


# Generate dynamic repository table
def render(repos):

    lines = [
        "## Recently updated repositories",
        "",
        "Automatically selected from my public, non-fork, "
        "non-archived repositories by last push.",
        "",
        "| Repository | Language | Stars | Last push (UTC) |",
        "|---|---|---:|---|",
    ]

    for repo in repos:

        name = repo["name"]

        url = (
            f"https://github.com/"
            f"{quote(USER, safe='')}/"
            f"{quote(name, safe='')}"
        )

        description = md(repo.get("description"))

        if len(description) > 160:
            description = description[:157].rstrip("\\") + "..."

        title = f"**[{md(name)}]({url})**"

        if description:
            title += f"<br>{description}"

        language = md(repo.get("language") or "—")
        stars = int(repo.get("stargazers_count", 0))
        updated = md((repo.get("pushed_at") or "—")[:10])

        lines.append(
            f"| {title} | {language} | {stars} | {updated} |"
        )

    if not repos:

        lines = [
            "## Recently updated repositories",
            "",
            "No matching public repositories yet.",
        ]

    lines.extend([
        "",
        f"[View all repositories]"
        f"(https://github.com/{quote(USER, safe='')}?tab=repositories)",
    ])

    return START + "\n\n" + "\n".join(lines) + "\n\n" + END


# Update README while preserving existing design
def update_readme(old, section):

    if START in old or END in old:

        if (
            old.count(START) != 1
            or old.count(END) != 1
            or old.index(START) > old.index(END)
        ):
            raise ValueError(
                "Invalid repository section markers; README unchanged"
            )

        return re.sub(
            re.escape(START) + r".*?" + re.escape(END),
            lambda _: section,
            old,
            count=1,
            flags=re.S,
        )

    if ANCHOR in old:

        return old.replace(
            ANCHOR,
            section + "\n\n" + ANCHOR,
            1,
        )

    return old.rstrip() + "\n\n" + section + "\n"


# Main function
def main():

    path = ROOT / "README.md"

    old = path.read_text(encoding="utf-8")

    repositories = get_repositories()

    section = render(repositories)

    new = update_readme(old, section)

    if new != old:

        path.write_text(new, encoding="utf-8")

        print("README updated successfully.")

    else:

        print("No repository changes detected.")


if __name__ == "__main__":
    main()

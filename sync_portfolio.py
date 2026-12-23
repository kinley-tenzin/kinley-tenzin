
import argparse
import json
import re
import urllib.request
import urllib.parse
import zipfile
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if ROOT.name == "scripts":
    ROOT = ROOT.parent

FIELDS = {
    "profile": "name,title,hero_intro,about,location,linkedin_url,github_url",
    "projects": "title,category,short_description,my_role,tools,outcome,github_url,demo_url,featured",
    "skills": "name,category,level",
    "experience": "title,organization,location,start_date,end_date,description,skills_used",
    "education": "degree,institution,location,major,start_year,end_year,description,relevant_subjects",
    "achievements": "title,organization,date,description,external_url",
    "certificates": "title,issuer,issue_date,description,external_url",
    "site_settings": "sections_enabled",
}


# Load Supabase configuration
def load_env(path):

    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            matches = [
                name for name in archive.namelist()
                if name.endswith("/.env") or name == ".env"
            ]

            if len(matches) != 1:
                raise ValueError(
                    "ZIP must contain exactly one .env file"
                )

            raw = archive.read(matches[0]).decode("utf-8-sig")

    else:
        env_path = path / ".env" if path.is_dir() else path
        raw = env_path.read_text(encoding="utf-8-sig")

    env = {}

    for line in raw.splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip("\"'")

    return env


# Fetch public portfolio records from Supabase
def fetch_portfolio(path):

    env = load_env(path)

    base_url = env.get("VITE_SUPABASE_URL", "").rstrip("/")
    base_url = base_url.removesuffix("/rest/v1")

    api_key = env.get("VITE_SUPABASE_ANON_KEY", "")

    if not base_url.startswith("https://") or not api_key:
        raise ValueError("Missing Supabase URL or public anon key")

    if api_key.startswith("sb_secret_"):
        raise ValueError("Use only a public Supabase key")

    # Reject JWT service-role credentials
    if api_key.count(".") == 2:
        import base64

        payload = api_key.split(".")[1]
        payload += "=" * (-len(payload) % 4)

        claims = json.loads(base64.urlsafe_b64decode(payload))

        if claims.get("role") != "anon":
            raise ValueError("Use only the Supabase anon key")

    result = {}

    for table, fields in FIELDS.items():

        params = {"select": fields}

        if table not in ("profile", "site_settings"):
            params["visible"] = "eq.true"
            params["order"] = "sort_order"

        url = (
            f"{base_url}/rest/v1/{table}?"
            + urllib.parse.urlencode(params)
        )

        request = urllib.request.Request(
            url,
            headers={
                "apikey": api_key,
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
            },
        )

        try:
            with urllib.request.urlopen(
                request, timeout=20
            ) as response:

                result[table] = json.load(response)

            print(f"[SUCCESS] Fetched {table}")

        except Exception as error:
            raise RuntimeError(
                f"Could not fetch {table}: "
                f"{type(error).__name__}. README unchanged."
            ) from None

    if not result.get("profile"):
        raise ValueError("No public profile records found")

    return result


# Escape Markdown characters
def md(value):

    value = html.escape(str(value or ""), quote=False)

    value = re.sub(
        r"([\\`*_{}\[\]()#!|])",
        r"\\\1",
        value
    )

    return value.replace("\r", " ").replace("\n", " ").strip()


def format_items(value):

    if not isinstance(value, list):
        value = [value]

    return ", ".join(md(item) for item in value if item)


def link(url, label):

    url = str(url or "")
    parsed = urllib.parse.urlparse(url)

    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or any(c in url for c in "<>\r\n ")
    ):
        return ""

    return f"[{label}](<{url}>)"


# Generate portfolio Markdown
def generate_markdown(data):

    profile = data["profile"][0]

    settings = (data.get("site_settings") or [{}])[0]
    enabled = settings.get("sections_enabled") or {}

    output = []

    # About Me
    output.extend([
        "## 👨‍💻 About Me",
        "",
        f"**{md(profile.get('name'))}**",
        "",
        f"**{md(profile.get('title'))}**",
        "",
    ])

    for field in ("hero_intro", "about", "location"):
        if profile.get(field):
            output.extend([md(profile[field]), ""])

    # Social Links
    for field, label in [
        ("linkedin_url", "LinkedIn"),
        ("github_url", "GitHub"),
    ]:
        social = link(profile.get(field), label)

        if social:
            output.append(social + "  ")

    output.append("")

    # Technical Skills
    if data.get("skills") and enabled.get("skills", True):

        output.extend(["## 🛠️ Technical Skills", ""])

        categories = {}

        for skill in data["skills"]:

            category = skill.get("category") or "Other"
            name = md(skill.get("name"))

            if skill.get("level"):
                name += f" ({md(skill['level'])})"

            categories.setdefault(category, []).append(name)

        for category, skills in categories.items():

            output.append(
                f"- **{md(category)}:** "
                + ", ".join(skills)
            )

        output.append("")

    # Portfolio Sections
    sections = [
        ("projects", "🚀 Projects", "title", "category"),
        ("experience", "💼 Experience", "title", "organization"),
        ("education", "🎓 Education", "degree", "institution"),
        ("achievements", "🏆 Achievements", "title", "organization"),
        ("certificates", "📜 Certifications", "title", "issuer"),
    ]

    for table, heading, primary, secondary in sections:

        records = data.get(table, [])

        if not records or not enabled.get(table, True):
            continue

        output.extend([f"## {heading}", ""])

        for record in records:

            title = md(record.get(primary))
            subtitle = md(record.get(secondary))

            output.extend([f"### {title}", ""])

            if subtitle:
                output.extend([f"**{subtitle}**", ""])

            # Dates
            dates = " – ".join(
                md(record[field])
                for field in (
                    "start_date",
                    "end_date",
                    "start_year",
                    "end_year",
                )
                if record.get(field)
            )

            if not dates:
                dates = md(
                    record.get("issue_date")
                    or record.get("date")
                )

            if dates:
                output.extend([f"*{dates}*", ""])

            # Descriptions
            fields = [
                ("location", "Location"),
                ("major", "Major"),
                ("short_description", "Overview"),
                ("description", "Description"),
                ("my_role", "My Role"),
                ("outcome", "Outcome"),
            ]

            for field, label in fields:

                if record.get(field):
                    output.append(
                        f"- **{label}:** {md(record[field])}"
                    )

            # Technologies and related skills
            for field, label in [
                ("tools", "Technologies"),
                ("skills_used", "Skills"),
                ("relevant_subjects", "Subjects"),
            ]:

                if record.get(field):
                    output.append(
                        f"- **{label}:** "
                        + format_items(record[field])
                    )

            # Project and external links
            links = []

            for field, label in [
                ("github_url", "Source Code"),
                ("demo_url", "Live Demo"),
                ("external_url", "More Information"),
            ]:

                item = link(record.get(field), label)

                if item:
                    links.append(item)

            if links:
                output.extend(["", " | ".join(links)])

            output.extend(["", "---", ""])

    return "\n".join(output).strip()


# Update README without removing the existing SVG design
def update_readme(content):

    readme_path = ROOT / "README.md"

    if not readme_path.exists():
        raise FileNotFoundError("README.md not found")

    original = readme_path.read_text(encoding="utf-8")

    start = "<!-- PORTFOLIO_SYNC_START -->"
    end = "<!-- PORTFOLIO_SYNC_END -->"

    pattern = re.escape(start) + r".*?" + re.escape(end)

    replacement = f"{start}\n\n{content}\n\n{end}"

    updated, count = re.subn(
        pattern,
        lambda _: replacement,
        original,
        flags=re.DOTALL,
    )

    if count != 1:
        raise ValueError(
            "README sync markers missing or duplicated"
        )

    readme_path.write_text(updated, encoding="utf-8")

    print("\n[SUCCESS] README.md updated successfully!")
    print("Review the generated content before committing.")


# Main entry point
def main():

    parser = argparse.ArgumentParser(
        description="Sync portfolio data into GitHub README"
    )

    parser.add_argument(
        "portfolio",
        type=Path,
        help="Path to Portfolio.zip, portfolio folder or .env"
    )

    args = parser.parse_args()

    try:

        print("Synchronising Kinley Tenzin's portfolio...\n")

        data = fetch_portfolio(args.portfolio)
        content = generate_markdown(data)

        update_readme(content)

    except Exception as error:
        parser.exit(1, f"[ERROR] {error}\n")


if __name__ == "__main__":
    main()

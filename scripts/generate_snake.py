
import os
import json
import calendar
import urllib.request
from pathlib import Path
from datetime import date

USERNAME = "kinley-tenzin"

TOKEN = os.environ.get("GITHUB_TOKEN")

OUTPUT = Path(__file__).resolve().parents[1] / "dist"
OUTPUT.mkdir(parents=True, exist_ok=True)

COLORS = {
    "NONE": "#161b22",
    "FIRST_QUARTILE": "#0e4429",
    "SECOND_QUARTILE": "#006d32",
    "THIRD_QUARTILE": "#26a641",
    "FOURTH_QUARTILE": "#39d353",
}


# Fetch actual GitHub contributions

def fetch_contributions():

    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is missing.")

    query = """
    query($username: String!) {
      user(login: $username) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                weekday
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """

    payload = json.dumps({
        "query": query,
        "variables": {"username": USERNAME}
    }).encode("utf-8")

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Kinley-Contribution-Snake"
        }
    )

    with urllib.request.urlopen(
        request, timeout=30
    ) as response:
        data = json.load(response)

    if data.get("errors"):
        raise RuntimeError(str(data["errors"]))

    return data["data"]["user"][
        "contributionsCollection"
    ]["contributionCalendar"]


# Generate animated SVG

def generate_svg(data):

    weeks = data["weeks"]
    total = data["totalContributions"]

    width = 900
    height = 240

    start_x = 56
    start_y = 99

    pitch = 15
    size = 12

    route = []

    for column in range(len(weeks)):
        rows = (
            range(7)
            if column % 2 == 0
            else range(6, -1, -1)
        )

        for row in rows:
            route.append((column, row))

    if not route:
        raise ValueError("Contribution calendar is empty.")

    route_index = {
        position: i
        for i, position in enumerate(route)
    }

    snake_length = 10
    duration = 32

    # Include time for the snake to leave the grid.
    frames = len(route) + snake_length + 1

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" '
        f'role="img">',

        '<title>Kinley Tenzin contribution activity</title>',

        """
        <defs>
          <linearGradient id="border">
            <stop offset="0%" stop-color="#d946ef"/>
            <stop offset="50%" stop-color="#818cf8"/>
            <stop offset="100%" stop-color="#22d3ee"/>
          </linearGradient>
        </defs>

        <rect x="2" y="2" width="896" height="236"
              rx="14" fill="#0d1117"
              stroke="url(#border)" stroke-width="1.3"/>

        <g font-family="monospace">

        <text x="24" y="34" font-size="17"
              font-weight="bold" fill="#79c0ff">
          CONTRIBUTION ACTIVITY
        </text>
        """,

        f'<text x="24" y="61" font-size="15" '
        f'fill="#c9d1d9">'
        f'<tspan font-weight="bold" fill="#f0f6fc">'
        f'{total:,}</tspan> contributions in the last year'
        f'</text>'
    ]

    # Month labels based on actual dates

    previous_month = None
    last_label_column = -4

    for column, week in enumerate(weeks):

        days = week["contributionDays"]

        if not days:
            continue

        first = date.fromisoformat(days[0]["date"])

        month = (first.year, first.month)

        if (
            month != previous_month
            and column - last_label_column >= 3
        ):

            month_name = calendar.month_abbr[first.month]
            x = start_x + column * pitch

            svg.append(
                f'<text x="{x}" y="88" '
                f'font-size="11" fill="#8b949e">'
                f'{month_name}</text>'
            )

            previous_month = month
            last_label_column = column

    # Weekday labels

    for label, row in [
        ("Mon", 1),
        ("Wed", 3),
        ("Fri", 5)
    ]:

        y = start_y + row * pitch + 10

        svg.append(
            f'<text x="20" y="{y}" '
            f'font-size="10" fill="#8b949e">'
            f'{label}</text>'
        )

    # Actual contribution squares

    for column, week in enumerate(weeks):

        for day in week["contributionDays"]:

            row = day["weekday"]
            count = day["contributionCount"]

            color = COLORS.get(
                day["contributionLevel"],
                COLORS["NONE"]
            )

            x = start_x + column * pitch
            y = start_y + row * pitch

            svg.append(
                f'<rect x="{x}" y="{y}" '
                f'width="{size}" height="{size}" '
                f'rx="2.3" fill="{color}">'
            )

            svg.append(
                f'<title>{day["date"]}: '
                f'{count} contributions</title>'
            )

            # Turn active squares dark when eaten.
            # Restore them at the start of the next loop.

            if count > 0:

                index = route_index[(column, row)]

                moment = (index + 1) / frames

                svg.append(
                    f'<animate attributeName="fill" '
                    f'values="{color};{COLORS["NONE"]};'
                    f'{color}" '
                    f'keyTimes="0;{moment:.8f};1" '
                    f'calcMode="discrete" '
                    f'dur="{duration}s" '
                    f'repeatCount="indefinite"/>'
                )

            svg.append("</rect>")

    # Animated snake: body and head

    for segment in reversed(range(snake_length)):

        positions = []

        for frame in range(frames):

            index = frame - segment

            if 0 <= index < len(route):

                column, row = route[index]

                x = start_x + column * pitch - 1
                y = start_y + row * pitch - 1

                positions.append(f"{x} {y}")

            else:
                positions.append("-100 -100")

        # Return to the initial position at loop end.
        positions.append(positions[0])

        values = ";".join(positions)

        key_times = ";".join(
            f"{i / frames:.8f}"
            for i in range(frames + 1)
        )

        color = (
            "#d8b4fe" if segment == 0
            else "#a855f7"
        )

        opacity = max(0.55, 1 - segment * 0.045)

        svg.append('<g transform="translate(-100 -100)">')

        svg.append(
            f'<animateTransform '
            f'attributeName="transform" '
            f'type="translate" '
            f'values="{values}" '
            f'keyTimes="{key_times}" '
            f'calcMode="discrete" '
            f'dur="{duration}s" '
            f'repeatCount="indefinite"/>'
        )

        svg.append(
            f'<rect width="14" height="14" '
            f'rx="3.5" fill="{color}" '
            f'opacity="{opacity}"/>'
        )

        # Snake eyes

        if segment == 0:

            svg.append(
                '<circle cx="4" cy="4" r="1.4" '
                'fill="#23143d"/>'
                '<circle cx="10" cy="4" r="1.4" '
                'fill="#23143d"/>'
            )

        svg.append("</g>")

    # Contribution intensity legend

    svg.append(
        '<text x="716" y="221" font-size="10" '
        'fill="#8b949e">Less</text>'
    )

    for index, color in enumerate(COLORS.values()):

        x = 748 + index * 15

        svg.append(
            f'<rect x="{x}" y="211" '
            f'width="12" height="12" '
            f'rx="2" fill="{color}"/>'
        )

    svg.append(
        '<text x="827" y="221" font-size="10" '
        'fill="#8b949e">More</text>'
    )

    svg.append("</g></svg>")

    file = OUTPUT / "contribution-snake.svg"

    file.write_text(
        "\n".join(svg),
        encoding="utf-8"
    )

    print(f"Generated: {file}")
    print(f"Actual contributions: {total}")


if __name__ == "__main__":

    contribution_data = fetch_contributions()

    generate_svg(contribution_data)

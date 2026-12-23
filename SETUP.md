# Setup guide

1. Create a public repository named `kinley-tenzin` under the `kinley-tenzin` account (or use the existing profile repository).
2. Copy every file and folder from this package into the repository root, including the hidden `.github` directory. Commit to the default branch.
3. Open **Settings > Actions > General**. Make sure Actions are enabled and the repository permits the workflows to write contents. An organization or branch protection policy may restrict this.
4. Open **Actions > Update profile > Run workflow**. This uses the automatically supplied GitHub token and Python's standard library to refresh the public statistics and, if the API permits, the contribution calendar. No personal access token is required for the basic public stats. If the calendar query is unavailable, the workflow preserves the previous activity graphic rather than fabricating data.
5. Optional: run **Actions > Snake > Run workflow**. Once the `output` branch contains `github-contribution-grid-snake-dark.svg`, uncomment the snake image line in README.md (remove the surrounding HTML comment). The snake uses third-party actions; review their code and pin to a trusted commit if required by your security policy.
6. Visit https://github.com/kinley-tenzin and verify the appearance. SVG animations can vary by renderer; the header is readable without animation.

## Editing

- `assets/header.svg` — ASCII portrait, header copy, and animated cursor.
- `assets/about.svg` — profile introduction.
- `assets/skills.svg` — technologies.
- `assets/project-*.svg` — project cards; change links in README.md too.
- `stats/` — generated graphics; do not edit unless changing the design.
- `scripts/update_stats.py` — statistics generator.

## Import your full portfolio details locally

The uploaded Portfolio.zip contains frontend source, not the personal records: they are loaded at runtime from Supabase. This package includes the confirmed focus areas, technologies used by the projects, and the public portfolio's process section. The exact biography, education, experience, certifications, achievements and skill levels still require the public database records.

From this profile repository directory, run (Windows PowerShell example):

```powershell
python scripts/sync_portfolio.py "C:\Users\YourName\Downloads\Portfolio.zip"
```

Alternatively pass the extracted Portfolio directory or the path to its .env file. The script reads the browser-facing Supabase configuration locally, queries the same public tables as the portfolio and filters collections to visible records. It inserts the resulting Markdown into README.md between the sync markers. It does not upload configuration, alter the database, or read private contact messages. Add `--include-email` only if you want to publish your public portfolio email in the README. Review the resulting README before committing. If a public query fails, the existing README is preserved.

**Do not upload Portfolio.zip, its .env, or its .git directory to your public profile repository.** The zip is only an input to the local script. The generated profile package contains no Supabase keys.

## Content notes

- `Portfolio/src/pages/Portfolio.tsx` supplies the four focus areas, final-year/student and opportunity labels, development process, and public Supabase queries. The student label reflects the uploaded source, not independent confirmation of current enrollment.
- `Portfolio/index.html` identifies Kinley Tenzin and the portfolio's cybersecurity, machine learning, and full-stack focus.
- `Portfolio/package.json` and the application source support the portfolio technology stack; the other technologies come from the existing public GitHub repositories. These are technologies used in projects, not independently verified proficiency levels.
- Public database requests from the generation environment failed to connect, so actual personal records were not retrieved. The local sync script is provided for that purpose. Its formatting was tested against sample records, not live Supabase data.
- GitHub Actions and SVG animations require verification on the live profile.

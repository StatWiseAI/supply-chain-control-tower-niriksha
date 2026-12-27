# GitHub Repository Architecture

This describes how the class GitHub Organization and each student's repo
should be set up, so every project is graded the same way and nothing gets
lost.

## 1. Organization structure

The instructor creates one GitHub Organization for the course (e.g.
`bi-course-2026`). Inside it, **one repository per student**, named:

```
supply-chain-controltower-<student-lastname>
```

Example: `supply-chain-controltower-djeudeu`

Each student is added as an **Admin/Write** collaborator on their own repo
only. The instructor has **Owner** access to the org so all repos are
visible in one place for grading.

## 2. Starter repo → student repo

1. Instructor pushes this entire project skeleton (everything in this
   package) to a template repo, e.g. `supply-chain-controltower-TEMPLATE`,
   and marks it as a **GitHub Template Repository** (Settings > Template
   repository checkbox).
2. Each student clicks **"Use this template"** on GitHub to create their
   own copy inside the class Organization — this avoids messy forks and
   keeps commit history clean and student-owned.
3. Student clones their own repo locally and starts working.

## 3. Branching model (kept simple on purpose)

- `main` — always working, this is what gets graded and what Streamlit
  Cloud deploys from.
- Students may use feature branches (`feature/dax-measures`,
  `feature/agent-tuning`) and open Pull Requests into `main` if the
  instructor wants to grade commit history/PR discipline — optional, see
  course rubric.

## 4. What must be committed

| Path | Commit? | Notes |
|---|---|---|
| `src/` | ✅ Yes | All ETL + model code |
| `streamlit_app/` | ✅ Yes | |
| `powerbi/POWER_BI_GUIDE.md` | ✅ Yes | |
| `docs/` | ✅ Yes | |
| `requirements.txt`, `.gitignore`, `README.md` | ✅ Yes | |
| `data/supply_chain_orders.csv` | ✅ Yes (recommended) | Small enough to commit; makes the repo self-contained for grading without needing to rerun the generator |
| `data/powerbi/*.csv` | ✅ Yes (recommended) | Same reasoning — the Streamlit Cloud deployment reads these directly |
| `*.pbix` (Power BI file) | ✅ Yes | Add to `powerbi/` folder. It's a binary file, so Git won't diff it nicely, but it needs to be submitted |
| `.streamlit/secrets.toml` | ❌ **Never** | Real API keys — already in `.gitignore` |
| `.venv/`, `__pycache__/` | ❌ Never | Already in `.gitignore` |

## 5. Suggested commit checkpoints (for grading milestones)

1. `Initial commit: project skeleton from template`
2. `Data pipeline: generate + clean dataset`
3. `ML models: forecasting, stockout risk, supplier clustering`
4. `Power BI dashboard v1: core pages and DAX measures`
5. `Streamlit AI agent: working chat + dashboard tabs`
6. `Final polish: README, insights write-up, deployment links`

## 6. Deployment links to include in the repo README

Once deployed (see `docs/STEP_BY_STEP_GUIDE.md`, Part 5), each student adds
to the top of their `README.md`:

```markdown
🔗 **Live app:** https://<your-app-name>.streamlit.app
📊 **Power BI report:** <link if published to Power BI Service>
```

## 7. Grading visibility

Because every student repo lives inside the same Organization, the
instructor can:
- Browse all repos from one Organization page
- Use GitHub's Insights tab per repo to see commit frequency (useful for
  detecting last-minute single-commit submissions)
- Clone all repos at once via the GitHub CLI for offline grading:
  `gh repo list bi-course-2026 --limit 100`

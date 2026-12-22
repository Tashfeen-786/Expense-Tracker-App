# GitHub Publishing Guide — Expense Tracker App

**Developed by Mohammad Tashfeen**

Step-by-step guide to publish this project. **Nothing is pushed automatically by
this project** — you run these commands yourself on your own machine/account.

---

## 1. Repository settings

| Field | Recommended value |
|---|---|
| Repository name | `Expense-Tracker-App-using-Data-Science` |
| Description | `A complete Expense Tracker web app built with Data Science: Streamlit dashboard, SQLite storage, CSV/Excel import with validation, budgets with alerts, rule-based insights and PDF reports. 115 passing tests. Developed by Mohammad Tashfeen.` |
| Visibility | Public (portfolio) |
| Topics/tags | `python` `data-science` `streamlit` `pandas` `sqlite` `plotly` `expense-tracker` `personal-finance` `fintech` `data-visualization` `pytest` `portfolio-project` |
| Website field | Leave empty — do NOT invent a deployment URL (no live deployment exists for this project) |
| Default branch | `main` |

## 2. Before the first push

1. Copy the project folder (already ZIP-ready) to your machine.
2. Confirm `.gitignore` is present (it excludes `data/database/*.db`,
   `__pycache__/`, `.venv/`, generated outputs) — **no user database or
   credentials will ever be committed**.
3. Confirm `LICENSE` and the "Developed by Mohammad Tashfeen" credits are
   intact in README.md and the app footer.
4. Optional local run to sanity-check: `py -3.12 -m streamlit run app\main.py`.

## 3. Commands (copy-paste ready, PowerShell)

```powershell
cd Expense-Tracker-App

git init
git add .
git commit -m "feat: complete Expense Tracker App - Streamlit dashboard, SQLite CRUD, import/export, budgets and insights engine"
git branch -M main
git remote add origin https://github.com/<your-username>/Expense-Tracker-App-using-Data-Science.git
git push -u origin main
```

## 4. Suggested commit message plan (if you re-split the history)

| Order | Commit message |
|---|---|
| 1 | `chore: project scaffolding, config and folder structure` |
| 2 | `feat: SQLite schema, connection layer and user repository with PBKDF2 auth` |
| 3 | `feat: transaction manager with validation and CRUD operations` |
| 4 | `feat: data cleaning pipeline with quality report and feature engineering` |
| 5 | `feat: analytics modules - metrics, categories, trends, patterns` |
| 6 | `feat: budget manager with configurable alert thresholds` |
| 7 | `feat: rule-based insights engine with transparent calculation basis` |
| 8 | `feat: CSV/Excel importer with quality report and exporter` |
| 9 | `feat: report generation - CSV, Excel, TXT and multi-section PDF` |
| 10 | `feat: Streamlit app - 10 pages, components, auth and navigation` |
| 11 | `feat: synthetic dataset generator with seasonal patterns and dirty rows` |
| 12 | `test: 115 pytest tests covering pipeline, budgets, insights and isolation` |
| 13 | `docs: README, technical documentation and interview preparation` |
| 14 | `chore: screenshot automation and EDA chart generation scripts` |
| 15 | `chore: license, requirements, windows launchers and gitignore` |

## 5. Post-push checklist

- [ ] README renders with screenshots (check relative paths `images/...`)
- [ ] Add the repository topics under ⚙️ About → Topics
- [ ] Verify no `.db` files in the repo (search "expense_tracker.db")
- [ ] Verify LICENSE shows your name; README credits "Developed by Mohammad
      Tashfeen"
- [ ] Pin the repository on your profile
- [ ] Optional: add a link to this repo on LinkedIn using the prepared post

## 6. Keeping it updated

```powershell
git add .
git commit -m "docs: update testing report after latest run"
git push
```

Regenerate screenshots/charts before pushing if you changed UI or analytics:
`python scripts\generate_charts.py` and `python scripts\take_screenshots.py`
(with the app running).

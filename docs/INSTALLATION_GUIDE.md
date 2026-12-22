# Installation Guide — Expense Tracker App

**Developed by Mohammad Tashfeen**

Verified on Windows (Python 3.12 via `py -3.12`) and Linux (Python 3.13).
No GPU, no paid services, no cloud deployment required.

---

## 1. Prerequisites

| Requirement | Minimum |
|---|---|
| Python | 3.12 recommended (3.10+ works) |
| RAM | 4 GB |
| Disk | ~500 MB (project + dependencies) |
| OS | Windows 10/11, macOS, or Linux |
| Browser | Any modern browser (the app opens at http://localhost:8501) |

Check Python on Windows:

```powershell
py -3.12 --version
```

If `py` is missing, install Python 3.12 from python.org with the
"Add python.exe to PATH" option ticked, then use `python` instead of `py -3.12`.

## 2. Get the project

```powershell
# After unzipping Expense-Tracker-App-Complete.zip
cd Expense-Tracker-App
```

## 3. (Recommended) Create a virtual environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

> PowerShell execution policy note: if activation is blocked, run
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once.

## 4. Install dependencies

```powershell
py -3.12 -m pip install --upgrade pip
py -3.12 -m pip install -r requirements.txt
```

This installs: pandas, numpy, streamlit, plotly, matplotlib, seaborn, openpyxl,
reportlab, pytest. (sqlite3 ships with Python.)

## 5. Generate the synthetic dataset (first run)

```powershell
py -3.12 scripts\generate_dataset.py
```

Expected output (exact values, seed = 42): `Raw dataset : 668 rows`,
`Clean dataset : 655 rows`, plus the printed data-quality report. Files appear in
`data/raw/`, `data/processed/` and `data/sample/`.

## 6. Start the application

```powershell
py -3.12 -m streamlit run app\main.py
```

The console prints `Local URL: http://localhost:8501` and the browser opens.
Windows users can simply double-click **run_project.bat** which performs steps
4–6 automatically.

## 7. First time in the app

1. Choose **Continue as Guest (demo)** — the guest account (display name
   *Mohammad Tashfeen*) loads 655 synthetic transactions and December budgets
   automatically, so every page has data.
2. Or create your own account (username, display name, password ≥ 6 chars) —
   your account starts empty; add transactions or use **Import & Export**.
3. Use the sidebar period filter to change the analysis window.

## 8. Run the tests

```powershell
py -3.12 -m pytest tests/ -v
```

Expected: **115 passed**. (Or run `run_tests.bat`.)

## 9. Generate reports / charts / screenshots

```powershell
py -3.12 scripts\generate_reports.py     # CSV/Excel/TXT/PDF pack -> outputs/reports/
py -3.12 scripts\generate_charts.py      # 10 EDA charts       -> images/graphs/

# Optional automated screenshots (requires a running app + Playwright):
py -3.12 -m pip install playwright
py -3.12 -m playwright install chromium
py -3.12 scripts\take_screenshots.py     # -> images/screenshots/
```

## 10. Quick troubleshooting

| Symptom | Fix |
|---|---|
| `streamlit: command not found` | Use `py -3.12 -m streamlit run app\main.py` |
| Port 8501 already in use | `--server.port 8502` |
| `ModuleNotFoundError: src` | Always run from the project root, not from `app/` |
| Guest demo shows empty pages | The sample files are missing — rerun step 5 |
| PowerShell blocks venv activation | See the execution-policy note above |

Full list: [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## 11. Where data lives

| Path | Contents |
|---|---|
| `data/database/expense_tracker.db` | Your SQLite database (accounts + your transactions). **Gitignored — never published.** |
| `data/raw/`, `data/processed/` | Synthetic sample dataset (regenerable) |
| `outputs/reports/`, `outputs/exports/` | Generated reports and exports |
| `images/screenshots/`, `images/graphs/` | Captures and EDA charts |

Deleting `data/database/expense_tracker.db` resets all accounts and data; the
schema is recreated on next start.

# Troubleshooting — Expense Tracker App

**Developed by Mohammad Tashfeen**

Real issues that can occur, with verified fixes. (Two of these were encountered
and fixed during this project's own build — marked ⭐.)

---

## Installation / startup

**1. `streamlit: command not found`**
Use the module form: `py -3.12 -m streamlit run app\main.py`. The `streamlit`
script may not be on PATH inside some environments.

**2. `ModuleNotFoundError: No module named 'src'`**
Run commands from the **project root** (the folder containing `requirements.txt`),
not from inside `app/` or `scripts/`. `main.py` inserts the project root into
`sys.path`, but scripts executed from another CWD may not resolve it.

**3. ⭐ Port 8501 already in use**
Another Streamlit instance is running. Stop it or use another port:
`py -3.12 -m streamlit run app\main.py --server.port 8502`.

**4. PowerShell blocks `.venv\Scripts\Activate.ps1`**
Run once: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`,
then reactivate. Or use `cmd` / `conda` environments instead.

**5. `py -3.12` not found on Windows**
Install Python 3.12 from python.org (tick "Add python.exe to PATH") or use
`python`/`python3` with version ≥ 3.10.

## Data / database

**6. Guest demo pages are empty ("No transactions…")**
The synthetic dataset files are missing. Regenerate them:
`py -3.12 scripts\generate_dataset.py`, then sign out and back in — the guest
account seeds itself on first sign-in.

**7. "Database is locked"**
Another process holds the SQLite file (e.g. two `streamlit` runs sharing one DB).
Close the other instance. SQLite allows concurrent readers; writers queue
briefly, and long external tools (DB browsers) can hold locks.

**8. Accidentally deleted the database**
`data/database/expense_tracker.db` is recreated automatically on next start
(schema only). Your accounts and transactions are gone; regenerate the sample
dataset and reseed the guest demo by signing in as guest. User data cannot be
recovered because it only ever lived in that local file — this is documented
behaviour for a local app.

**9. Import fails with "Unsupported file type"**
Only `.csv`, `.txt`, `.xlsx`, `.xls`, `.xlsm` are accepted. Export your data to
one of those formats first.

**10. Import reports rejected rows**
That is the validation pipeline doing its job — every rejection includes a reason
(missing date, amount ≤ 0, unknown category, bad type). Fix those rows in your
file (or remap columns in the mapping expander) and re-upload. ⭐ During this
build the file buffer was read twice and the second read failed; fixed by
seeking to the start of the stream before every read.

## Display / UI

**11. Rupee symbol shows as a box (□) on screenshots**
Your environment lacks a font with the ₹ glyph. On servers, install
`fonts-dejavu` (Debian/Ubuntu) or any font containing U+20B9. Desktop Windows and
macOS ship with one by default.

**12. Dark mode looks unusual**
The sidebar is intentionally dark (custom CSS). Charts use the `plotly_white`
template and stay readable in both modes.

**13. Old data shown after editing a transaction**
Each page reads through a cached loader that refreshes when data changes. If you
edited the database externally, press **R** (or rerun the page) to refresh.

## Screenshots / automation

**14. ⭐ Screenshots show the login page or identical pages**
`page.goto()` reloads create a new Streamlit session and lose the sign-in.
`scripts/take_screenshots.py` navigates via the sidebar links instead — do the
same in any custom automation.

**15. Playwright browser missing**
Run `python -m playwright install chromium` after `pip install playwright`.

## Reports

**16. PDF report looks minimal**
The PDF contains only sections supported by your current data (e.g. no budget
table when no budgets exist). Set budgets for the selected month to include them.

**17. Currency formatting looks like 9,23,377**
That is correct Indian digit grouping (lakh/crore style) used consistently across
the app, charts and reports.

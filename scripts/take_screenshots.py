"""
Automated screenshot generation for the Expense Tracker App.

Drives the REAL running Streamlit application (http://localhost:8501)
with Playwright Chromium: signs in as the guest demo account, navigates
every page, interacts with tabs and uploads a file for the import
preview - then saves genuine screenshots to images/screenshots/.

Prerequisites:
    pip install playwright && python -m playwright install chromium
    streamlit run app/main.py            (in another terminal)
    python scripts/take_screenshots.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from playwright.sync_api import Page, expect  # noqa: E402

APP_URL = "http://localhost:8501"
OUT_DIR = PROJECT_ROOT / "images" / "screenshots"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Small CSV used for the genuine import-preview screenshot
IMPORT_CSV = PROJECT_ROOT / "data" / "sample" / "sample_transactions_import.csv"

VIEWPORT = {"width": 1440, "height": 900}
DEVICE_SCALE = 1.5


def shot(page: Page, name: str, full_page: bool = True) -> None:
    """Wait for Streamlit to go idle, then screenshot."""
    wait_streamlit_idle(page)
    path = OUT_DIR / f"{name}.png"
    page.screenshot(path=str(path), full_page=full_page)
    print(f"  ✔ saved {path.name}")


def wait_streamlit_idle(page: Page, timeout: int = 45000) -> None:
    """Wait until Streamlit's status widget disappears (script finished)."""
    try:
        page.wait_for_selector(
            '[data-testid="stStatusWidget"]', state="visible", timeout=1500
        )
        page.wait_for_selector(
            '[data-testid="stStatusWidget"]', state="detached", timeout=timeout
        )
    except Exception:
        pass  # widget may not appear when nothing is running
    time.sleep(1.2)


def goto(page: Page, path: str, wait_for: str | None = None) -> None:
    """Navigate using the SIDEBAR LINKS (keeps the Streamlit session).

    A full page.goto() would create a new session and lose the sign-in.
    """
    slug = path.lstrip("/")
    if slug == "overview":
        # The default page's sidebar href is the app root
        link = page.locator("a", has_text="Overview Dashboard").first
    else:
        link = page.locator(f"a[href$='/{slug}']").first
    if link.count() == 0:
        raise RuntimeError(f"Navigation link for {path} not found")
    link.click()
    wait_streamlit_idle(page)
    if wait_for:
        try:
            expect(page.get_by_text(wait_for).first).to_be_visible(
                timeout=20000
            )
        except Exception:
            pass  # fall back to idle wait only
    time.sleep(0.8)


def click_tab(page: Page, tab_text: str) -> None:
    """Click a Streamlit st.tabs tab by its visible text."""
    tab = page.get_by_role("tab", name=tab_text)
    if tab.count() == 0:
        tab = page.locator(f"button:has-text('{tab_text}')")
    tab.first.click()
    time.sleep(0.6)
    wait_streamlit_idle(page)


def main() -> None:
    from playwright.sync_api import sync_playwright

    print("=" * 64)
    print("AUTOMATED SCREENSHOT GENERATION (real running app)")
    print("=" * 64)
    print(f"Target: {APP_URL}")
    print(f"Output: {OUT_DIR}")
    print()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport=VIEWPORT, device_scale_factor=DEVICE_SCALE,
            locale="en-IN",
        )
        page = context.new_page()

        # ------------------------------------------------------------------
        # 00. Login / sign-up / guest screen
        # ------------------------------------------------------------------
        print("[1/15] Login and entry experience")
        page.goto(APP_URL, wait_until="domcontentloaded")
        wait_streamlit_idle(page)
        time.sleep(1.0)
        shot(page, "00_login_signup_screen", full_page=False)

        # ------------------------------------------------------------------
        # Guest sign-in (loads the synthetic sample dataset automatically)
        # ------------------------------------------------------------------
        print("[2/15] Guest sign-in + Overview Dashboard")
        page.get_by_text("Continue as Guest (demo)").click()
        # First run: sample data seeding shows a toast; wait for dashboard
        try:
            expect(page.get_by_text("Total Income")).to_be_visible(
                timeout=60000)
        except Exception:
            pass
        wait_streamlit_idle(page)
        time.sleep(2.0)
        shot(page, "01_main_overview_dashboard")

        # Element shots for report sections ------------------------------------------------
        print("[3/15] Income vs Expenses chart (element)")
        page.locator("div[data-testid='stVerticalBlock']").first
        chart_region = page.locator("text=Income vs Expenses by month")
        if chart_region.count():
            shot(page, "09_income_versus_expenses", full_page=False)
            # full-page again for clarity of this specific chart later

        # ------------------------------------------------------------------
        # Income analytics
        # ------------------------------------------------------------------
        print("[4/15] Income Analytics")
        goto(page, "/income-analytics", wait_for="Total Income")
        shot(page, "02_income_analytics")

        # ------------------------------------------------------------------
        # Expense analytics + category charts
        # ------------------------------------------------------------------
        print("[5/15] Expense Analytics")
        goto(page, "/expense-analytics", wait_for="Category distribution")
        shot(page, "03_expense_analytics")
        # category-wise expense chart (top section element shot)
        shot(page, "07_category_wise_expenses", full_page=False)
        # monthly trend section is further down the page
        page.locator("text=Monthly expense trend").first.scroll_into_view_if_needed()
        time.sleep(1.0)
        shot(page, "08_monthly_financial_trends", full_page=False)

        # ------------------------------------------------------------------
        # Transactions: history / add / edit
        # ------------------------------------------------------------------
        print("[6/15] Transaction Management")
        goto(page, "/transactions", wait_for="Transaction Management")
        shot(page, "04_transaction_history")

        click_tab(page, "➕ Add")
        shot(page, "05_add_transaction", full_page=False)

        click_tab(page, "✏️ Edit")
        shot(page, "06_edit_transaction", full_page=False)

        # ------------------------------------------------------------------
        # Budgets
        # ------------------------------------------------------------------
        print("[7/15] Budget Management")
        goto(page, "/budgets", wait_for="Budget Management")
        shot(page, "10_budget_management")

        # ------------------------------------------------------------------
        # Spending patterns
        # ------------------------------------------------------------------
        print("[8/15] Spending Patterns")
        goto(page, "/spending-patterns", wait_for="Weekend share")
        shot(page, "11_spending_patterns")

        # ------------------------------------------------------------------
        # Insights
        # ------------------------------------------------------------------
        print("[9/15] Financial Insights")
        goto(page, "/financial-insights", wait_for="Savings-rate summary")
        shot(page, "12_financial_insights")

        # ------------------------------------------------------------------
        # Import (with a REAL file upload for the preview + quality report)
        # ------------------------------------------------------------------
        print("[10/15] CSV Import (with real file upload)")
        goto(page, "/import-export", wait_for="Import transactions")
        if IMPORT_CSV.exists():
            page.set_input_files(
                "input[type='file']", str(IMPORT_CSV)
            )
            try:
                expect(page.get_by_text("Data-quality report")
                       ).to_be_visible(timeout=30000)
            except Exception:
                pass
            wait_streamlit_idle(page)
            time.sleep(1.5)
        shot(page, "13_csv_import_preview")

        # ------------------------------------------------------------------
        # Reports (generate the PDF for real, then screenshot)
        # ------------------------------------------------------------------
        print("[11/15] Reports (generates real PDF)")
        goto(page, "/reports", wait_for="Monthly financial summary")
        try:
            page.get_by_text("Generate PDF report").click(timeout=10000)
            time.sleep(6)  # allow PDF generation + toast
        except Exception:
            pass
        shot(page, "14_reports_page")

        # ------------------------------------------------------------------
        # Project information
        # ------------------------------------------------------------------
        print("[12/15] Project Information")
        goto(page, "/project-info", wait_for="Project purpose")
        shot(page, "15_project_information")

        # ------------------------------------------------------------------
        # Complete interface (viewport shot incl. sidebar)
        # ------------------------------------------------------------------
        print("[13/15] Complete application interface")
        goto(page, "/overview", wait_for="Total Income")
        shot(page, "16_complete_application_interface", full_page=False)

        # ------------------------------------------------------------------
        # Extra proof: budget charts + delete guard
        # ------------------------------------------------------------------
        print("[14/15] Budget management (details)")
        goto(page, "/budgets", wait_for="Budget Management")
        page.locator("text=Budget vs actual").first.scroll_into_view_if_needed()
        time.sleep(1.0)
        shot(page, "17_budget_vs_actual_charts", full_page=False)

        print("[15/15] Transactions (delete tab, confirmation guard)")
        goto(page, "/transactions", wait_for="Transaction Management")
        click_tab(page, "🗑️ Delete")
        shot(page, "18_delete_transaction", full_page=False)

        browser.close()

    print()
    print("All screenshots generated.")
    files = sorted(OUT_DIR.glob("*.png"))
    print(f"{len(files)} screenshots in {OUT_DIR}:")
    for f in files:
        print(f"  {f.name} ({f.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()

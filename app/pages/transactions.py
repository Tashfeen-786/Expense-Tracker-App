"""
PAGE 2 - Transaction Management.

Add / edit / delete transactions with validation, a searchable and
filterable history, and CSV/Excel export of the filtered view. Every
operation writes to SQLite immediately.
"""

from datetime import date

import pandas as pd
import streamlit as st

from src.config import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    PAYMENT_METHODS,
    format_currency,
)
from src.transactions.exporter import (
    transactions_as_csv_bytes,
    transactions_as_excel_bytes,
)
from src.transactions.manager import TransactionManager
from src.utils import ValidationError, month_label

from app.components.ui import empty_state, kpi_card, kpi_row, money, note
from app.state import bump_data_version, get_period_df, manager


def _labelled_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Build display labels for transaction pickers (most recent first)."""
    ordered = df.sort_values(["date", "transaction_id"],
                             ascending=[False, False])
    labels = [
        f"{pd.Timestamp(r['date']):%d %b %Y} · {r['description'][:34]} · "
        f"{r['category']} · {format_currency(r['amount'])}"
        for _, r in ordered.iterrows()
    ]
    return pd.DataFrame({
        "id": ordered["transaction_id"].values,
        "label": labels,
    })


# ---------------------------------------------------------------------------
# TAB: ADD
# ---------------------------------------------------------------------------
def _render_add_tab() -> None:
    st.markdown("Fill in the details and press **Add transaction**. Amounts "
                "are stored as positive numbers; the type decides whether "
                "the value counts as income or expense.")
    col_a, col_b, col_c = st.columns(3)
    tx_type = col_a.selectbox("Transaction type", ["Expense", "Income"],
                              key="add_type")
    category_options = (EXPENSE_CATEGORIES if tx_type == "Expense"
                        else INCOME_CATEGORIES)
    category = col_b.selectbox("Category", category_options, key="add_category")
    payment = col_c.selectbox("Payment method", PAYMENT_METHODS,
                              key="add_payment")

    col_d, col_e = st.columns([1, 2])
    tx_date = col_d.date_input("Date", value=date.today(), key="add_date")
    amount = col_e.number_input("Amount (₹)", min_value=0.01, value=100.0,
                                step=10.0, format="%.2f", key="add_amount")

    description = st.text_input("Description",
                                placeholder="e.g. Weekly grocery shopping",
                                key="add_description")
    notes = st.text_input("Notes (optional)", key="add_notes")

    if st.button("➕ Add transaction", type="primary"):
        try:
            tx_id = manager().add_transaction(
                user_id=st.session_state["user"]["id"],
                date=tx_date,
                description=description,
                amount=float(amount),
                category=category,
                transaction_type=tx_type,
                payment_method=payment,
                notes=notes,
            )
            bump_data_version()
            st.toast(f"Transaction #{tx_id} saved successfully.", icon="✅")
            st.session_state["last_added"] = tx_id
        except ValidationError as exc:
            st.error(f"⚠️ Could not save: {exc}")


# ---------------------------------------------------------------------------
# TAB: HISTORY
# ---------------------------------------------------------------------------
def _render_history_tab() -> None:
    df = get_period_df()
    if df.empty:
        empty_state("No transactions in the selected period.")
        return

    st.markdown("**Filter the history** — these filters combine with the "
                "sidebar period.")
    f1, f2, f3, f4 = st.columns(4)
    month_options = sorted(df["year_month"].unique(), reverse=True)
    month_filter = f1.multiselect(
        "Month", month_options, format_func=month_label,
        key="hist_month",
    )
    type_filter = f2.selectbox("Type", ["All", "Income", "Expense"],
                               key="hist_type")
    category_filter = f3.multiselect(
        "Category", sorted(df["category"].unique()), key="hist_category",
    )
    payment_filter = f4.multiselect(
        "Payment method", sorted(df["payment_method"].unique()),
        key="hist_payment",
    )

    f5, f6, f7 = st.columns([1, 1, 2])
    min_amount = f5.number_input("Min amount (₹)", min_value=0.0,
                                 value=0.0, step=100.0, key="hist_min")
    max_amount = f6.number_input("Max amount (₹)", min_value=0.0,
                                 value=0.0, step=100.0,
                                 help="0 means no upper limit",
                                 key="hist_max")
    search = f7.text_input("Search description / notes", key="hist_search")

    filtered = df.copy()
    if month_filter:
        filtered = filtered[filtered["year_month"].isin(month_filter)]
    if type_filter != "All":
        filtered = filtered[filtered["transaction_type"] == type_filter]
    if category_filter:
        filtered = filtered[filtered["category"].isin(category_filter)]
    if payment_filter:
        filtered = filtered[filtered["payment_method"].isin(payment_filter)]
    if min_amount > 0:
        filtered = filtered[filtered["amount"] >= min_amount]
    if max_amount > 0:
        filtered = filtered[filtered["amount"] <= max_amount]
    if search:
        text = search.lower()
        filtered = filtered[
            filtered["description"].str.lower().str.contains(text, na=False)
            | filtered["notes"].astype(str).str.lower().str.contains(
                text, na=False)
        ]

    # Summary of the filtered view
    income_total = filtered.loc[
        filtered["transaction_type"] == "Income", "amount"].sum()
    expense_total = filtered.loc[
        filtered["transaction_type"] == "Expense", "amount"].sum()
    kpi_row([
        kpi_card("Filtered transactions", str(len(filtered)), tone="net",
                 icon="🧮"),
        kpi_card("Income in view", money(income_total), tone="income",
                 icon="💰"),
        kpi_card("Expenses in view", money(expense_total), tone="expense",
                 icon="🧾"),
        kpi_card("Net in view", money(income_total - expense_total),
                 tone="net", icon="⚖️"),
    ])

    display = pd.DataFrame({
        "Date": pd.to_datetime(filtered["date"]).dt.strftime("%d %b %Y"),
        "Description": filtered["description"],
        "Category": filtered["category"],
        "Amount": [format_currency(v) for v in filtered["amount"]],
        "Type": filtered["transaction_type"],
        "Payment": filtered["payment_method"],
        "Notes": filtered["notes"],
    }).sort_values("Date", ascending=False)
    st.dataframe(display, width='stretch', hide_index=True,
                 height=420)

    c1, c2 = st.columns(2)
    c1.download_button(
        "⬇️ Export filtered view (CSV)",
        data=transactions_as_csv_bytes(filtered),
        file_name="transactions_export.csv", mime="text/csv",
        width='stretch',
    )
    c2.download_button(
        "⬇️ Export filtered view (Excel)",
        data=transactions_as_excel_bytes(filtered),
        file_name="transactions_export.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width='stretch',
    )


# ---------------------------------------------------------------------------
# TAB: EDIT
# ---------------------------------------------------------------------------
def _render_edit_tab() -> None:
    df = get_period_df()
    if df.empty:
        empty_state("Nothing to edit yet - add a transaction first.")
        return

    options = _labelled_transactions(df)
    st.markdown("**Pick a transaction to edit.** The form is prefilled with "
                "its current values (most recent first).")
    choice = st.selectbox(
        "Transaction", options["label"], index=0, key="edit_pick",
    )
    tx_id = int(options.loc[options["label"] == choice, "id"].iloc[0])
    current = manager().get_transaction(st.session_state["user"]["id"], tx_id)
    if current is None:
        st.error("Transaction not found.")
        return

    is_income = current["transaction_type"] == "Income"
    category_options = (INCOME_CATEGORIES if is_income
                        else EXPENSE_CATEGORIES)

    with st.form("edit_form"):
        col_a, col_b, col_c = st.columns(3)
        tx_type = col_a.selectbox(
            "Transaction type", ["Expense", "Income"],
            index=0 if not is_income else 1, key="edit_type",
        )
        try:
            cat_index = category_options.index(current["category"])
        except ValueError:
            cat_index = 0
        category = col_b.selectbox("Category", category_options,
                                   index=cat_index, key="edit_category")
        try:
            pay_index = PAYMENT_METHODS.index(current["payment_method"])
        except ValueError:
            pay_index = 0
        payment = col_c.selectbox("Payment method", PAYMENT_METHODS,
                                  index=pay_index, key="edit_payment")

        col_d, col_e = st.columns([1, 2])
        tx_date = col_d.date_input(
            "Date", value=pd.Timestamp(current["date"]).date(),
            key="edit_date",
        )
        amount = col_e.number_input(
            "Amount (₹)", min_value=0.01,
            value=float(current["amount"]), step=10.0, format="%.2f",
            key="edit_amount",
        )
        description = st.text_input("Description",
                                    value=current["description"],
                                    key="edit_description")
        notes = st.text_input("Notes", value=current.get("notes", "") or "",
                              key="edit_notes")
        submitted = st.form_submit_button(
            "💾 Save changes", type="primary", width='stretch',
        )

    if submitted:
        try:
            ok = manager().update_transaction(
                st.session_state["user"]["id"], tx_id,
                date=tx_date,
                description=description,
                amount=float(amount),
                category=category,
                transaction_type=tx_type,
                payment_method=payment,
                notes=notes,
            )
            if ok:
                bump_data_version()
                st.toast(f"Transaction #{tx_id} updated.", icon="✅")
            else:
                st.error("Update failed - transaction not found.")
        except ValidationError as exc:
            st.error(f"⚠️ Could not update: {exc}")


# ---------------------------------------------------------------------------
# TAB: DELETE
# ---------------------------------------------------------------------------
def _render_delete_tab() -> None:
    df = get_period_df()
    if df.empty:
        empty_state("Nothing to delete yet.")
        return

    options = _labelled_transactions(df)
    choice = st.selectbox("Transaction to delete", options["label"],
                          index=0, key="delete_pick")
    tx_id = int(options.loc[options["label"] == choice, "id"].iloc[0])
    current = manager().get_transaction(st.session_state["user"]["id"], tx_id)
    if current:
        st.markdown(
            f"🗑️ You are about to delete: **{current['description']}** "
            f"({current['category']}, {format_currency(current['amount'])}, "
            f"{current['date']})"
        )
        confirm = st.checkbox(
            "Yes, I understand this permanently deletes the transaction.",
            key="delete_confirm",
        )
        if st.button("🗑️ Delete transaction", type="primary",
                     disabled=not confirm):
            ok = manager().delete_transaction(
                st.session_state["user"]["id"], tx_id
            )
            if ok:
                bump_data_version()
                st.toast(f"Transaction #{tx_id} deleted.", icon="🗑️")
            else:
                st.error("Delete failed - transaction not found.")
        if not confirm:
            note("Tick the confirmation box to enable deletion. Deletion is "
                 "permanent and cannot be undone.", "warn")


# ---------------------------------------------------------------------------
# PAGE
# ---------------------------------------------------------------------------
def run() -> None:
    page_title = "💳 Transaction Management"
    st.markdown(f"<h1 class='app-title'>{page_title}</h1>",
                unsafe_allow_html=True)
    st.markdown(
        "<div class='app-subtitle'>Add, view, edit and delete transactions. "
        "All changes are saved to the local SQLite database immediately.</div>",
        unsafe_allow_html=True,
    )

    add_tab, history_tab, edit_tab, delete_tab = st.tabs(
        ["➕ Add", "📜 History", "✏️ Edit", "🗑️ Delete"]
    )
    with add_tab:
        _render_add_tab()
    with history_tab:
        _render_history_tab()
    with edit_tab:
        _render_edit_tab()
    with delete_tab:
        _render_delete_tab()

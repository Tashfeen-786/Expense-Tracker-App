"""
Application entry experience: sign in, sign up and guest/demo access.

Local authentication is implemented with PBKDF2-hashed passwords stored
in SQLite (never plaintext). There is no email verification or OAuth in
this educational version - those are documented as optional enhancements
in the project docs rather than fake buttons.
"""

from __future__ import annotations

import streamlit as st

from src.database.user_repository import (
    authenticate,
    create_user,
    get_or_create_guest,
)


def _set_user(user: dict) -> None:
    st.session_state["user"] = {
        "id": int(user["id"]),
        "username": user["username"],
        "display_name": user["display_name"],
        "is_guest": bool(user.get("is_guest", 0)),
    }


def sign_out() -> None:
    st.session_state["user"] = None
    st.cache_data.clear()


def _signin_tab() -> None:
    with st.form("signin_form", clear_on_submit=False):
        st.markdown("**Sign in to your account**")
        username = st.text_input("Username", key="si_username")
        password = st.text_input("Password", type="password",
                                 key="si_password")
        submitted = st.form_submit_button("Sign in", width='stretch')
    if submitted:
        user = authenticate(username, password)
        if user is None:
            st.error("Incorrect username or password. Please try again.")
        else:
            _set_user(user)
            st.rerun()


def _signup_tab() -> None:
    with st.form("signup_form", clear_on_submit=False):
        st.markdown("**Create a new account**")
        username = st.text_input(
            "Username", key="su_username",
            help="Used to sign in. Letters and numbers recommended.",
        )
        display_name = st.text_input("Display name", key="su_display")
        col1, col2 = st.columns(2)
        password = col1.text_input("Password (min 6 characters)",
                                   type="password", key="su_password")
        confirm = col2.text_input("Confirm password", type="password",
                                  key="su_confirm")
        submitted = st.form_submit_button("Create account",
                                          width='stretch')
    if submitted:
        if not username.strip() or not display_name.strip():
            st.error("Username and display name are required.")
            return
        if password != confirm:
            st.error("Passwords do not match.")
            return
        try:
            create_user(username, display_name, password)
        except ValueError as exc:
            st.error(str(exc))
            return
        user = authenticate(username, password)
        _set_user(user)
        st.rerun()


def _guest_button() -> None:
    if st.button("👤 Continue as Guest (demo)", width='stretch',
                 type="secondary"):
        user = get_or_create_guest()
        _set_user(user)
        # The demo account loads the synthetic sample dataset on first use
        from src.config import DB_PATH
        from src.transactions.manager import TransactionManager

        from app.state import seed_sample_data

        if TransactionManager(DB_PATH).count_transactions(user["id"]) == 0:
            inserted = seed_sample_data(user["id"])
            if inserted:
                st.toast(
                    f"Loaded {inserted} synthetic sample transactions "
                    "(clearly labelled demo data).",
                    icon="🧪",
                )
        st.rerun()


def render_auth_screen() -> None:
    """Full-screen sign-in / sign-up / guest experience."""
    st.markdown(
        """
        <div class='auth-hero'>
          <h1>💰 Expense Tracker App</h1>
          <p>Record, organize and analyze your income and expenses with
             interactive dashboards, budgets and data-driven insights.</p>
          <span class='auth-badge'>Educational Data Science project ·
          Local SQLite storage · No bank connections</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.15, 1], gap="large")
    with left:
        tabs = st.tabs(["🔑 Sign in", "🆕 Sign up"])
        with tabs[0]:
            _signin_tab()
        with tabs[1]:
            _signup_tab()
        st.markdown("")
        _guest_button()
    with right:
        st.markdown(
            """
            **About this app**
            - 📊 Interactive dashboard with income, expense and savings KPIs
            - 🧾 Full transaction management (add, edit, delete, search)
            - 📁 CSV / Excel import with validation and duplicate detection
            - 🎯 Monthly budgets with configurable alerts
            - 🔍 Rule-based financial insights computed from your own data
            - 📄 Exportable CSV, Excel and PDF reports

            **Guest access** loads a synthetic sample dataset (one full year)
            so every feature can be explored instantly. Your own account
            starts empty — add transactions or import a file.

            🔒 Passwords are hashed (PBKDF2) and each account's data is kept
            isolated in the local SQLite database.
            """
        )

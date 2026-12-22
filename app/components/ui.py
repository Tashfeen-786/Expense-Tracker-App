"""
UI helpers: global styles, page headers, KPI cards, notes, chips, footer.
Kept presentation-only - business logic lives in src/.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.config import APP_STYLES, AUTHOR_CREDIT, format_currency


def apply_custom_css() -> None:
    """Load the app stylesheet.

    Injected on EVERY script run: Streamlit replaces the content DOM on
    each rerun, so a once-per-session guard would drop the <style> tag
    after the first interaction.
    """
    css = APP_STYLES.read_text(encoding="utf-8") if APP_STYLES.exists() else ""
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def page_header(title: str, subtitle: str = "") -> None:
    st.markdown(f"<h1 class='app-title'>{title}</h1>", unsafe_allow_html=True)
    if subtitle:
        st.markdown(f"<div class='app-subtitle'>{subtitle}</div>",
                    unsafe_allow_html=True)


def section_header(title: str) -> None:
    st.markdown(f"<div class='section-header'>{title}</div>",
                unsafe_allow_html=True)


def kpi_card(label: str, value: str, tone: str = "net",
             foot: str = "", icon: str = "") -> str:
    """One KPI card as HTML (compose several with kpi_row)."""
    value_class = {
        "income": "income", "expense": "expense",
    }.get(tone, "")
    foot_html = f"<div class='kpi-foot'>{foot}</div>" if foot else ""
    return (
        f"<div class='kpi-card kpi-{tone}'>"
        f"<div class='kpi-label'>{icon} {label}</div>"
        f"<div class='kpi-value {value_class}'>{value}</div>"
        f"{foot_html}</div>"
    )


def kpi_row(cards: list[str]) -> None:
    html = "<div class='kpi-row'>" + "".join(cards) + "</div>"
    st.markdown(html, unsafe_allow_html=True)


def note(text: str, kind: str = "info") -> None:
    """Small coloured note box. kind: info | warn | danger | success."""
    st.markdown(f"<div class='note-box note-{kind}'>{text}</div>",
                unsafe_allow_html=True)


def status_chip(status: str) -> str:
    """Coloured chip for budget statuses."""
    css = {
        "On Track": "on-track",
        "Approaching": "approaching",
        "Nearly Exhausted": "nearly",
        "Exceeded": "exceeded",
        "No Data": "nodata",
    }.get(status, "nodata")
    return f"<span class='chip {css}'>{status}</span>"


def insight_card(icon: str, title: str, detail: str, basis: str,
                 tone: str = "neutral") -> str:
    return (
        f"<div class='insight-card tone-{tone}'>"
        f"<div class='insight-title'>{icon} {title}</div>"
        f"<div class='insight-detail'>{detail}</div>"
        f"<div class='insight-basis'>How it is calculated: {basis}</div>"
        f"</div>"
    )


def empty_state(message: str, hint: str = "") -> None:
    st.markdown(
        f"<div class='note-box note-info'>ℹ️ <b>{message}</b>"
        + (f"<br>{hint}" if hint else "")
        + "</div>",
        unsafe_allow_html=True,
    )


def footer() -> None:
    st.markdown(
        "<div class='app-footer'>"
        f"{AUTHOR_CREDIT} &nbsp;·&nbsp; Expense Tracker App — an educational "
        "Data Science project &nbsp;·&nbsp; All amounts in ₹ (INR) "
        "&nbsp;·&nbsp; Sample data is synthetic and clearly labelled"
        "</div>",
        unsafe_allow_html=True,
    )


def money(value, decimals: int = 0) -> str:
    """Consistent currency formatting for the UI."""
    return format_currency(value, decimals=decimals)

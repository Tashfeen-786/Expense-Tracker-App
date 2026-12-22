"""
Plotly chart builders with a consistent, honest design:
- readable titles and axis labels
- ₹ (INR) formatting on hover and axes
- bar axes start at zero (no misleading truncated scales)
- a single shared colour palette
"""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go

from src.config import format_compact_currency

# Shared palette
C_PRIMARY = "#2563eb"
C_INCOME = "#16a34a"
C_EXPENSE = "#ef4444"
C_WARNING = "#f59e0b"
C_PURPLE = "#7c3aed"
C_TEAL = "#0ea5e9"
C_SLATE = "#64748b"

PALETTE = [
    "#2563eb", "#0ea5e9", "#16a34a", "#f59e0b", "#ef4444",
    "#7c3aed", "#14b8a6", "#f97316", "#8b5cf6", "#64748b",
    "#ec4899", "#84cc16", "#6366f1", "#f43f5e", "#22d3ee",
]

BASE_LAYOUT = dict(
    template="plotly_white",
    margin=dict(l=10, r=10, t=14, b=10),
    hoverlabel=dict(font_size=12),
    font=dict(family="Segoe UI, Inter, sans-serif", size=12),
    legend=dict(orientation="h", yanchor="bottom", y=1.02,
                xanchor="left", x=0),
)


def _style(fig: go.Figure, title: str = None, y_title: str = "Amount (₹)"):
    """Apply the shared layout.

    Plot titles are intentionally NOT rendered - every chart sits under a
    styled section header in the app, and a second Plotly title would
    overlap it. The `title` argument is accepted for backwards
    compatibility but ignored.
    """
    fig.update_layout(**BASE_LAYOUT)
    if y_title is not None:
        fig.update_yaxes(title_text=y_title, tickprefix="", gridcolor="#eef2f7")
    fig.update_xaxes(gridcolor="#eef2f7")
    return fig


def month_labels(order: list[str]) -> list[str]:
    """'2025-03' -> 'Mar 25' for compact axis labels."""
    import pandas as pd

    out = []
    for key in order:
        try:
            out.append(pd.Timestamp(f"{key}-01").strftime("%b %y"))
        except Exception:
            out.append(key)
    return out


def fig_income_vs_expense(monthly_df, title="Monthly Income vs Expenses"):
    """Grouped bars for income/expense with a net-cash-flow line."""
    if monthly_df.empty:
        return None
    fig = go.Figure()
    fig.add_bar(
        x=monthly_df["year_month"], y=monthly_df["income"],
        name="Income", marker_color=C_INCOME,
        hovertemplate="Income %{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in monthly_df["income"]],
    )
    fig.add_bar(
        x=monthly_df["year_month"], y=monthly_df["expense"],
        name="Expense", marker_color=C_EXPENSE,
        hovertemplate="Expense %{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in monthly_df["expense"]],
    )
    fig.add_scatter(
        x=monthly_df["year_month"], y=monthly_df["net_cash_flow"],
        name="Net cash flow", mode="lines+markers",
        line=dict(color=C_PRIMARY, width=3),
        hovertemplate="Net %{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)]
                    for v in monthly_df["net_cash_flow"]],
    )
    fig.update_layout(
        barmode="group",
        xaxis=dict(categoryorder="array",
                   categoryarray=monthly_df["year_month"].tolist()),
    )
    return _style(fig, title)


def fig_monthly_trend(trend_df, value_col: str, color: str,
                      title: str, line_name: str):
    if trend_df.empty:
        return None
    fig = go.Figure()
    fig.add_scatter(
        x=trend_df["year_month"], y=trend_df[value_col],
        mode="lines+markers", name=line_name,
        line=dict(color=color, width=3, shape="spline"),
        fill="tozeroy" if color == C_EXPENSE else None,
        fillcolor="rgba(239,68,68,0.08)" if color == C_EXPENSE else None,
        hovertemplate="%{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in trend_df[value_col]],
    )
    fig.update_layout(
        xaxis=dict(categoryorder="array",
                   categoryarray=trend_df["year_month"].tolist()),
    )
    return _style(fig, title)


def fig_category_donut(summary_df, title="Expense Distribution by Category"):
    """Donut of category shares; small categories grouped as 'Other'."""
    if summary_df.empty:
        return None
    data = summary_df[["category", "total"]].copy()
    if len(data) > 9:
        head = data.head(8)
        other = data.tail(len(data) - 8)["total"].sum()
        data = pd_concat_head_other(head, other)
    fig = px.pie(
        data, names="category", values="total", hole=0.55,
        color_discrete_sequence=PALETTE,
    )
    fig.update_traces(
        textposition="inside", textinfo="percent",
        hovertemplate="%{label}: %{customdata}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in data["total"]],
    )
    return _style(fig, title, y_title="")


def pd_concat_head_other(head, other_total):
    import pandas as pd

    rows = head.to_dict("records")
    rows.append({"category": "Other (combined)", "total": float(other_total)})
    return pd.DataFrame(rows)


def fig_category_bar(summary_df, title="Spending by Category",
                     horizontal: bool = True):
    if summary_df.empty:
        return None
    data = summary_df
    if horizontal:
        fig = go.Figure()
        fig.add_bar(
            x=data["total"][::-1], y=data["category"][::-1],
            orientation="h", marker_color=C_PRIMARY,
            hovertemplate="%{customdata[0]}<extra></extra>",
            customdata=[[format_compact_currency(v)] for v in data["total"][::-1]],
        )
        fig.update_layout(height=max(320, 34 * len(data)))
        fig.update_xaxes(title_text="Amount (₹)")
        fig.update_yaxes(title_text="")
        return _style(fig, title)
    fig = go.Figure()
    fig.add_bar(
        x=data["category"], y=data["total"], marker_color=C_PRIMARY,
        hovertemplate="%{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in data["total"]],
    )
    fig.update_layout(xaxis_tickangle=-30)
    return _style(fig, title)


def fig_payment_methods(summary_df, title="Payment Method Usage"):
    if summary_df.empty:
        return None
    fig = go.Figure()
    fig.add_bar(
        x=summary_df["payment_method"], y=summary_df["count"],
        marker_color=C_TEAL, name="Transactions",
        hovertemplate="%{x}: %{y} transactions<extra></extra>",
    )
    fig.add_scatter(
        x=summary_df["payment_method"], y=summary_df["expense_total"],
        mode="markers", name="Expense amount",
        marker=dict(size=12, color=C_EXPENSE, symbol="diamond"),
        xaxis="x", yaxis="y2",
        hovertemplate="%{x} expenses: %{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)]
                    for v in summary_df["expense_total"]],
    )
    fig.update_layout(
        yaxis=dict(title="Transactions"),
        yaxis2=dict(title="Expense (₹)", overlaying="y", side="right",
                    showgrid=False),
    )
    return _style(fig, title, y_title=None)


def fig_weekday_pattern(pattern_df, title="Expenses by Weekday"):
    if pattern_df.empty:
        return None
    fig = go.Figure()
    fig.add_bar(
        x=pattern_df["weekday"], y=pattern_df["total"],
        marker_color=[C_WARNING if d in ("Saturday", "Sunday") else C_PRIMARY
                      for d in pattern_df["weekday"]],
        hovertemplate="%{x}: %{customdata[0]} (%{customdata[1]} txns)<extra></extra>",
        customdata=[[format_compact_currency(t), int(c)]
                    for t, c in zip(pattern_df["total"], pattern_df["count"])],
    )
    return _style(fig, title)


def fig_budget_vs_actual(status_df, title="Budget vs Actual Spending"):
    if status_df is None or status_df.empty:
        return None
    fig = go.Figure()
    fig.add_bar(
        x=status_df["category"], y=status_df["budget_amount"],
        name="Budget", marker_color="#93c5fd",
        hovertemplate="Budget %{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in status_df["budget_amount"]],
    )
    fig.add_bar(
        x=status_df["category"], y=status_df["spent"],
        name="Spent", marker_color=C_EXPENSE,
        hovertemplate="Spent %{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in status_df["spent"]],
    )
    fig.update_layout(barmode="group", xaxis_tickangle=-15)
    return _style(fig, title)


def fig_category_month_heatmap(pivot_df,
                               title="Category Spending Heatmap (monthly ₹)"):
    if pivot_df is None or pivot_df.empty:
        return None
    cols = list(pivot_df.columns)
    fig = go.Figure(go.Heatmap(
        z=pivot_df.values,
        x=[month_labels([c])[0] for c in cols],
        y=pivot_df.index,
        colorscale="Blues",
        hovertemplate="%{y} · %{x}: %{customdata}<extra></extra>",
        customdata=[[format_compact_currency(v) for v in row]
                    for row in pivot_df.values],
        colorbar=dict(title="₹"),
    ))
    fig.update_layout(height=420)
    return _style(fig, title, y_title="Category")


def fig_income_sources(income_summary, title="Income Sources"):
    if income_summary.empty:
        return None
    fig = px.pie(
        income_summary, names="category", values="total", hole=0.55,
        color_discrete_sequence=["#16a34a", "#22c55e", "#84cc16",
                                 "#0ea5e9", "#64748b"],
    )
    fig.update_traces(
        textposition="inside", textinfo="percent",
        hovertemplate="%{label}: %{customdata}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in income_summary["total"]],
    )
    return _style(fig, title, y_title="")


def fig_transaction_frequency(freq_df, title="Transaction Frequency per Month"):
    if freq_df.empty:
        return None
    fig = go.Figure()
    fig.add_scatter(
        x=freq_df["year_month"], y=freq_df["transactions"],
        mode="lines+markers", name="Transactions",
        line=dict(color=C_PURPLE, width=3),
        hovertemplate="%{y} transactions<extra></extra>",
    )
    fig.update_layout(
        xaxis=dict(categoryorder="array",
                   categoryarray=freq_df["year_month"].tolist()),
    )
    return _style(fig, title, y_title="Transactions")


def fig_day_of_month(pattern_df, title="Average Expense by Day of Month"):
    if pattern_df.empty:
        return None
    fig = go.Figure()
    fig.add_bar(
        x=pattern_df["day_of_month"], y=pattern_df["total"],
        marker_color=C_TEAL,
        hovertemplate="Day %{x}: %{customdata[0]}<extra></extra>",
        customdata=[[format_compact_currency(v)] for v in pattern_df["total"]],
    )
    fig.update_xaxes(title_text="Day of month", dtick=2)
    return _style(fig, title)


def show_chart(fig, empty_message="No data available for this chart yet."):
    """Render a figure or a friendly empty-state message."""
    import streamlit as st

    if fig is None:
        st.info(empty_message)
    else:
        st.plotly_chart(fig, width='stretch', config={
            "displayModeBar": False,
        })

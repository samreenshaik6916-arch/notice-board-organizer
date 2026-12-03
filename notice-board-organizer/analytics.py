"""
analytics.py - Summary Statistics & Matplotlib Visualization Helpers
Notice Board Organizer - Smart Local Notice Management System
"""

from collections import Counter
from datetime import date
from typing import Any

from utils import CATEGORIES, PRIORITIES, parse_date, refresh_statuses


def compute_analytics(
    notices: list[dict[str, Any]],
    reference_date: date | None = None,
) -> dict[str, Any]:
    """Compute real summary counts, category, priority, status, and monthly metrics."""
    ref = reference_date or date.today()
    refreshed = refresh_statuses(notices, reference_date=ref)

    status_counts = Counter({"ACTIVE": 0, "UPCOMING": 0, "EXPIRED": 0})
    category_counts = Counter({cat: 0 for cat in CATEGORIES})
    priority_counts = Counter({prio: 0 for prio in PRIORITIES})
    monthly_counts: Counter[str] = Counter()

    expiring_soon = 0
    for notice in refreshed:
        status = str(notice.get("Status", "EXPIRED"))
        category = str(notice.get("Category", "General"))
        priority = str(notice.get("Priority", "Medium"))

        status_counts[status] += 1
        category_counts[category] += 1
        priority_counts[priority] += 1

        n_dt = parse_date(str(notice.get("Notice Date", "")))
        e_dt = parse_date(str(notice.get("Expiry Date", "")))
        if n_dt:
            monthly_counts[n_dt.strftime("%Y-%m")] += 1
        if status == "ACTIVE" and e_dt:
            if 0 <= (e_dt - ref).days <= 3:
                expiring_soon += 1

    sorted_months = sorted(monthly_counts.keys())
    monthly_series = [
        {
            "month_key": m,
            "month_label": f"{m[5:7]}-{m[:4]}",
            "count": monthly_counts[m],
        }
        for m in sorted_months
    ]

    return {
        "total": len(refreshed),
        "active": status_counts["ACTIVE"],
        "upcoming": status_counts["UPCOMING"],
        "expired": status_counts["EXPIRED"],
        "expiring_soon": expiring_soon,
        "status_counts": dict(status_counts),
        "category_counts": dict(category_counts),
        "priority_counts": dict(priority_counts),
        "monthly_series": monthly_series,
    }


def _style_dark_axes(fig: Any, ax: Any, title: str) -> None:
    """Apply consistent dark navy + cyan academic theme to Matplotlib charts."""
    fig.patch.set_facecolor("#0B162C")
    ax.set_facecolor("#0F1D36")
    ax.set_title(title, color="#F8FAFC", fontsize=12, fontweight="bold", pad=12)
    ax.tick_params(colors="#CBD5E1", labelsize=9)
    for spine in ax.spines.values():
        spine.set_color("#1E3A5F")


def plot_status_chart(notices: list[dict[str, Any]]):
    """Create a Matplotlib donut chart for Notice Status distribution."""
    import matplotlib.pyplot as plt

    stats = compute_analytics(notices)["status_counts"]
    labels = ["ACTIVE", "UPCOMING", "EXPIRED"]
    values = [stats.get(lbl, 0) for lbl in labels]
    colors = ["#06B6D4", "#38BDF8", "#64748B"]

    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    fig.patch.set_facecolor("#0B162C")
    ax.set_facecolor("#0B162C")

    if sum(values) == 0:
        ax.text(
            0.5,
            0.5,
            "No notice data available",
            ha="center",
            va="center",
            color="#94A3B8",
            fontsize=11,
        )
        ax.axis("off")
        return fig

    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        colors=colors,
        autopct=lambda pct: f"{pct:.0f}%" if pct > 0 else "",
        startangle=140,
        wedgeprops={"width": 0.45, "edgecolor": "#0B162C", "linewidth": 2},
        textprops={"color": "#E2E8F0", "fontsize": 9.5},
    )
    for at in autotexts:
        at.set_color("#071124")
        at.set_fontweight("bold")

    ax.set_title("Notice Status Distribution", color="#F8FAFC", fontsize=12, fontweight="bold")
    fig.tight_layout()
    return fig


def plot_category_chart(notices: list[dict[str, Any]]):
    """Create a Matplotlib bar chart for Notice Category distribution."""
    import matplotlib.pyplot as plt

    cat_counts = compute_analytics(notices)["category_counts"]
    categories = list(cat_counts.keys())
    counts = [cat_counts[c] for c in categories]

    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    _style_dark_axes(fig, ax, "Notices by Category")

    bars = ax.bar(categories, counts, color="#0EA5E9", edgecolor="#38BDF8", linewidth=0.8)
    ax.set_ylabel("Count", color="#CBD5E1", fontsize=9.5)
    ax.tick_params(axis="x", rotation=25)
    ax.grid(axis="y", color="#1E3A5F", linestyle="--", linewidth=0.6, alpha=0.6)
    ax.set_axisbelow(True)

    for bar in bars:
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            height + 0.15,
            f"{int(height)}",
            ha="center",
            va="bottom",
            color="#F8FAFC",
            fontsize=8.5,
        )

    fig.tight_layout()
    return fig


def plot_priority_chart(notices: list[dict[str, Any]]):
    """Create a Matplotlib horizontal bar chart for Priority counts."""
    import matplotlib.pyplot as plt

    prio_counts = compute_analytics(notices)["priority_counts"]
    priorities = list(prio_counts.keys())
    counts = [prio_counts[p] for p in priorities]
    palette = ["#38BDF8", "#0EA5E9", "#F59E0B", "#EF4444"]

    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    _style_dark_axes(fig, ax, "Notices by Priority")

    bars = ax.barh(priorities, counts, color=palette)
    ax.set_xlabel("Count", color="#CBD5E1", fontsize=9.5)
    ax.grid(axis="x", color="#1E3A5F", linestyle="--", linewidth=0.6, alpha=0.6)
    ax.set_axisbelow(True)

    for bar in bars:
        width = bar.get_width()
        ax.text(
            width + 0.15,
            bar.get_y() + bar.get_height() / 2,
            f"{int(width)}",
            va="center",
            ha="left",
            color="#F8FAFC",
            fontsize=8.5,
        )

    fig.tight_layout()
    return fig


def plot_monthly_trend_chart(notices: list[dict[str, Any]]):
    """Create a Matplotlib line chart for Notices per Month."""
    import matplotlib.pyplot as plt

    series = compute_analytics(notices)["monthly_series"]
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    _style_dark_axes(fig, ax, "Notices Published by Month")

    if not series:
        ax.text(
            0.5,
            0.5,
            "Insufficient date data",
            ha="center",
            va="center",
            color="#94A3B8",
            fontsize=11,
        )
        fig.tight_layout()
        return fig

    labels = [pt["month_label"] for pt in series]
    counts = [pt["count"] for pt in series]

    ax.plot(labels, counts, marker="o", color="#22D3EE", linewidth=2.2, markersize=6)
    ax.fill_between(labels, counts, color="#06B6D4", alpha=0.15)
    ax.set_ylabel("Notices", color="#CBD5E1", fontsize=9.5)
    ax.grid(True, color="#1E3A5F", linestyle="--", linewidth=0.6, alpha=0.6)
    ax.set_axisbelow(True)

    for x, y in zip(labels, counts):
        ax.text(x, y + 0.25, str(y), ha="center", color="#F8FAFC", fontsize=8.5)

    fig.tight_layout()
    return fig

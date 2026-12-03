"""
app.py - Streamlit Web Application Entry Point
NOTICE BOARD ORGANIZER - Smart Local Notice Management System

Run locally with:
    streamlit run app.py
"""

from datetime import date, timedelta
import pandas as pd
import streamlit as st

from analytics import (
    compute_analytics,
    plot_category_chart,
    plot_monthly_trend_chart,
    plot_priority_chart,
    plot_status_chart,
)
from database import (
    add_notice,
    delete_notice,
    load_demo_data,
    load_notices,
    update_notice,
)
from export import (
    generate_csv_report,
    generate_json_report,
    generate_markdown_report,
    generate_report,
    generate_text_report,
)
from utils import (
    CATEGORIES,
    PRIORITIES,
    VALID_STATUSES,
    filter_notices,
    format_date,
    generate_next_id,
    get_warnings,
    parse_date,
    search_notices,
)

# -----------------------------------------------------------------------------
# Page Configuration & Styling
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Notice Board Organizer",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #071124;
        color: #F8FAFC;
    }
    section[data-testid="stSidebar"] {
        background-color: #0B162C;
        border-right: 1px solid #1E3A5F;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0B1A34 0%, #0F2747 100%);
        border: 1px solid #1E3A5F;
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.25rem;
    }
    .hero-title {
        font-size: 1.75rem;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0;
        letter-spacing: 0.02em;
    }
    .hero-subtitle {
        color: #38BDF8;
        font-size: 0.95rem;
        margin-top: 0.2rem;
        margin-bottom: 0.4rem;
        font-weight: 500;
    }
    .hero-welcome {
        color: #CBD5E1;
        font-size: 0.95rem;
        margin: 0;
    }
    div[data-testid="stMetric"] {
        background-color: #0F1D36;
        border: 1px solid #1E3A5F;
        border-radius: 10px;
        padding: 0.9rem 1.1rem;
    }
    div[data-testid="stMetricLabel"] {
        color: #94A3B8 !important;
        font-weight: 600;
        text-transform: uppercase;
        font-size: 0.78rem;
        letter-spacing: 0.05em;
    }
    div[data-testid="stMetricValue"] {
        color: #22D3EE !important;
        font-weight: 700;
    }
    .notice-card {
        background-color: #0F1D36;
        border: 1px solid #1E3A5F;
        border-radius: 10px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
    }
    .app-footer {
        margin-top: 2.5rem;
        padding-top: 1rem;
        border-top: 1px solid #1E3A5F;
        text-align: center;
        color: #94A3B8;
        font-size: 0.85rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_footer() -> None:
    st.markdown(
        '<div class="app-footer">Notice Board Organizer | Python + Streamlit</div>',
        unsafe_allow_html=True,
    )


def render_warnings(notices: list[dict]) -> None:
    """Display dynamic warning indicators derived from actual notice data."""
    warnings = get_warnings(notices)
    if not warnings:
        st.success("All clear: no expired, critical, or expiring-soon notices require attention.")
        return

    for item in warnings:
        msg = f"**{item['title']}:** {item['message']} (IDs: {', '.join(item['notice_ids'][:6])}{'...' if len(item['notice_ids']) > 6 else ''})"
        if item["level"] == "error":
            st.error(msg)
        elif item["level"] == "warning":
            st.warning(msg)
        else:
            st.info(msg)


def render_dashboard(notices: list[dict]) -> None:
    st.markdown(
        """
        <div class="hero-banner">
            <div class="hero-title">NOTICE BOARD ORGANIZER</div>
            <div class="hero-subtitle">Smart Local Notice Management System</div>
            <p class="hero-welcome">Manage campus notices easily, efficiently, and reliably.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    stats = compute_analytics(notices)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("TOTAL NOTICES", stats["total"])
    col2.metric("ACTIVE", stats["active"])
    col3.metric("UPCOMING", stats["upcoming"])
    col4.metric("EXPIRED", stats["expired"])

    st.subheader("Warning Indicators")
    render_warnings(notices)

    st.subheader("Notice Distribution Overview")
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.pyplot(plot_status_chart(notices), use_container_width=True)
    with chart_col2:
        st.pyplot(plot_category_chart(notices), use_container_width=True)

    st.subheader("Recent Notices")
    if not notices:
        st.info("No notices found. Use 'Add Notice' or 'Load Demo Data' in the sidebar.")
        return

    sorted_notices = sorted(
        notices,
        key=lambda n: parse_date(str(n.get("Notice Date", ""))) or date.min,
        reverse=True,
    )[:10]
    df_recent = pd.DataFrame(sorted_notices)[
        ["Notice ID", "Title", "Category", "Priority", "Notice Date", "Expiry Date", "Status"]
    ]
    st.dataframe(df_recent, use_container_width=True, hide_index=True)


def render_add_notice(notices: list[dict]) -> None:
    st.title("Add New Notice")
    st.write("Create a campus notice. Status is calculated automatically from the dates entered.")

    next_id = generate_next_id(notices)
    st.info(f"Assigned Notice ID: **{next_id}**")

    date_mode = st.radio(
        "Date Input Method",
        options=["Text Input (DD-MM-YYYY)", "Calendar Picker"],
        horizontal=True,
        help="Use Text Input to enter or test DD-MM-YYYY validation directly.",
    )

    with st.form("add_notice_form", clear_on_submit=False):
        title = st.text_input("Notice Title *", placeholder="e.g., Mid Semester Examination")
        description = st.text_area(
            "Description *",
            placeholder="Enter complete announcement details, venue, and instructions...",
            height=120,
        )

        c1, c2 = st.columns(2)
        category = c1.selectbox("Category *", options=CATEGORIES)
        priority = c2.selectbox("Priority *", options=PRIORITIES, index=1)

        d1, d2 = st.columns(2)
        if date_mode == "Text Input (DD-MM-YYYY)":
            notice_date_str = d1.text_input(
                "Notice Date (DD-MM-YYYY) *",
                value=format_date(date.today()),
                help="Required format: DD-MM-YYYY (example: 20-11-2026)",
            )
            expiry_date_str = d2.text_input(
                "Expiry Date (DD-MM-YYYY) *",
                value=format_date(date.today() + timedelta(days=7)),
                help="Must be on or after the Notice Date (DD-MM-YYYY)",
            )
        else:
            picked_notice = d1.date_input("Notice Date *", value=date.today())
            picked_expiry = d2.date_input(
                "Expiry Date *", value=date.today() + timedelta(days=7)
            )
            notice_date_str = format_date(picked_notice)
            expiry_date_str = format_date(picked_expiry)

        submitted = st.form_submit_button("ADD NOTICE", type="primary", use_container_width=True)

    if submitted:
        ok, created, errors = add_notice(
            title=title,
            description=description,
            category=category,
            priority=priority,
            notice_date=notice_date_str,
            expiry_date=expiry_date_str,
            notice_id=next_id,
        )
        if ok and created:
            st.success(
                f"Notice added successfully. ({created['Notice ID']} · Status: {created['Status']})"
            )
            st.rerun()
        else:
            for err in errors:
                st.error(err)


def render_view_notices(notices: list[dict]) -> None:
    st.title("View & Manage Notices")
    st.write("Inspect all notices, edit details, or safely delete outdated entries.")

    if not notices:
        st.info("No notices are currently stored. Add a notice or load demo data from the sidebar.")
        return

    df = pd.DataFrame(notices)[
        ["Notice ID", "Title", "Category", "Priority", "Notice Date", "Expiry Date", "Status"]
    ].rename(columns={"Notice ID": "ID"})
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Select a Notice to View, Edit, or Delete")

    options_map = {f"{n['Notice ID']} — {n['Title']}": n for n in notices}
    selected_label = st.selectbox("Choose Notice", options=list(options_map.keys()))
    selected = options_map[selected_label]

    st.markdown(
        f"""
        <div class="notice-card">
            <strong>{selected['Notice ID']} · {selected['Title']}</strong><br/>
            <span style="color:#38BDF8;">{selected['Category']}</span> ·
            <span>Priority: {selected['Priority']}</span> ·
            <span>Status: <strong>{selected['Status']}</strong></span> ·
            <span>{selected['Notice Date']} to {selected['Expiry Date']}</span>
            <p style="margin-top:0.6rem;color:#E2E8F0;">{selected['Description']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    edit_col, del_col = st.columns([2, 1])

    with edit_col:
        st.markdown("#### Edit Notice")
        with st.form(f"edit_form_{selected['Notice ID']}"):
            new_title = st.text_input("Title", value=selected["Title"])
            new_desc = st.text_area("Description", value=selected["Description"], height=110)

            ec1, ec2 = st.columns(2)
            cat_idx = CATEGORIES.index(selected["Category"]) if selected["Category"] in CATEGORIES else 0
            prio_idx = PRIORITIES.index(selected["Priority"]) if selected["Priority"] in PRIORITIES else 1
            new_cat = ec1.selectbox("Category", options=CATEGORIES, index=cat_idx)
            new_prio = ec2.selectbox("Priority", options=PRIORITIES, index=prio_idx)

            ed1, ed2 = st.columns(2)
            new_ndate = ed1.text_input("Notice Date (DD-MM-YYYY)", value=selected["Notice Date"])
            new_edate = ed2.text_input("Expiry Date (DD-MM-YYYY)", value=selected["Expiry Date"])

            save_btn = st.form_submit_button("Save Changes", type="primary")

        if save_btn:
            ok, updated, errors = update_notice(
                notice_id=selected["Notice ID"],
                title=new_title,
                description=new_desc,
                category=new_cat,
                priority=new_prio,
                notice_date=new_ndate,
                expiry_date=new_edate,
            )
            if ok and updated:
                st.success(
                    f"Notice {updated['Notice ID']} updated successfully (Status: {updated['Status']})."
                )
                st.rerun()
            else:
                for err in errors:
                    st.error(err)

    with del_col:
        st.markdown("#### Delete Notice")
        st.warning("Deletion permanently updates both CSV and JSON files.")
        confirm_delete = st.checkbox(
            f"Confirm permanent deletion of {selected['Notice ID']}",
            key=f"confirm_del_{selected['Notice ID']}",
        )
        if st.button(
            "Delete Selected Notice",
            type="secondary",
            disabled=not confirm_delete,
            use_container_width=True,
        ):
            ok, msg = delete_notice(selected["Notice ID"])
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)


def render_search_filter(notices: list[dict]) -> None:
    st.title("Search & Filter Notices")
    st.write("Search across titles, descriptions, categories, and IDs with combined filters.")

    keyword = st.text_input(
        "Keyword Search",
        placeholder="Search by keyword (e.g., exam, placement, library, N001)...",
    )

    f1, f2, f3 = st.columns(3)
    cat_filter = f1.selectbox("Category", options=["All"] + CATEGORIES)
    prio_filter = f2.selectbox("Priority", options=["All"] + PRIORITIES)
    status_filter = f3.selectbox("Status", options=["All", *VALID_STATUSES])

    use_date_range = st.checkbox("Filter by Notice Date Range")
    start_str = None
    end_str = None
    if use_date_range:
        dr1, dr2 = st.columns(2)
        start_str = format_date(dr1.date_input("From Date", value=date.today() - timedelta(days=30)))
        end_str = format_date(dr2.date_input("To Date", value=date.today() + timedelta(days=30)))

    searched = search_notices(notices, keyword)
    filtered = filter_notices(
        searched,
        category=cat_filter,
        priority=prio_filter,
        status=status_filter,
        start_date=start_str,
        end_date=end_str,
    )

    st.subheader(f"Matching Notices ({len(filtered)})")
    if not filtered:
        st.info("No notices matched your current search and filter criteria.")
        return

    df_filtered = pd.DataFrame(filtered)[
        ["Notice ID", "Title", "Category", "Priority", "Notice Date", "Expiry Date", "Status"]
    ].rename(columns={"Notice ID": "ID"})
    st.dataframe(df_filtered, use_container_width=True, hide_index=True)

    with st.expander("View Full Details of Matching Notices"):
        for item in filtered:
            st.markdown(
                f"**{item['Notice ID']} · {item['Title']}** ({item['Category']} | {item['Priority']} | {item['Status']})"
            )
            st.caption(f"Valid: {item['Notice Date']} to {item['Expiry Date']}")
            st.write(item["Description"])
            st.divider()


def render_analytics(notices: list[dict]) -> None:
    st.title("Notice Analytics")
    st.write("Visual breakdown computed directly from the live local notice dataset.")

    stats = compute_analytics(notices)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("TOTAL NOTICES", stats["total"])
    m2.metric("ACTIVE", stats["active"])
    m3.metric("UPCOMING", stats["upcoming"])
    m4.metric("EXPIRED", stats["expired"])

    if not notices:
        st.info("No notice records available to chart.")
        return

    r1c1, r1c2 = st.columns(2)
    with r1c1:
        st.pyplot(plot_status_chart(notices), use_container_width=True)
    with r1c2:
        st.pyplot(plot_category_chart(notices), use_container_width=True)

    r2c1, r2c2 = st.columns(2)
    with r2c1:
        st.pyplot(plot_priority_chart(notices), use_container_width=True)
    with r2c2:
        st.pyplot(plot_monthly_trend_chart(notices), use_container_width=True)

    t1, t2 = st.columns(2)
    with t1:
        st.subheader("Category Breakdown")
        cat_df = pd.DataFrame(
            [{"Category": k, "Count": v} for k, v in stats["category_counts"].items()]
        )
        st.dataframe(cat_df, use_container_width=True, hide_index=True)
    with t2:
        st.subheader("Priority Breakdown")
        prio_df = pd.DataFrame(
            [{"Priority": k, "Count": v} for k, v in stats["priority_counts"].items()]
        )
        st.dataframe(prio_df, use_container_width=True, hide_index=True)


def render_reports_export(notices: list[dict]) -> None:
    st.title("Reports & Data Export")
    st.write("Generate summary reports and download live application data completely offline.")

    if st.button("Save All Reports to reports/ Folder", type="primary"):
        try:
            generate_report(notices, save_to_disk=True)
            st.success(
                "Saved notice_report.csv, notice_report.txt, notice_report.md, and notice_report.json to reports/."
            )
        except Exception as exc:
            st.error(f"Unable to save reports to disk: {exc}")

    csv_payload = generate_csv_report(notices)
    json_payload = generate_json_report(notices)
    txt_payload = generate_text_report(notices)
    md_payload = generate_markdown_report(notices)

    st.subheader("Download Live Data & Reports")
    d1, d2, d3, d4 = st.columns(4)
    d1.download_button(
        label="Download CSV",
        data=csv_payload,
        file_name="notice_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
    d2.download_button(
        label="Download JSON",
        data=json_payload,
        file_name="notices_export.json",
        mime="application/json",
        use_container_width=True,
    )
    d3.download_button(
        label="Download Text Report",
        data=txt_payload,
        file_name="notice_report.txt",
        mime="text/plain",
        use_container_width=True,
    )
    d4.download_button(
        label="Download Markdown",
        data=md_payload,
        file_name="notice_report.md",
        mime="text/markdown",
        use_container_width=True,
    )

    st.subheader("Report Preview")
    st.text_area("Plain-Text Summary Report", value=txt_payload, height=400)


def render_about_project() -> None:
    st.title("About Project")
    st.subheader("NOTICE BOARD ORGANIZER — Smart Local Notice Management System")
    st.write(
        "A modular, offline-first campus notice management application built in Python and Streamlit. "
        "It stores records in structured local CSV and JSON files, enforces defensive DD-MM-YYYY input "
        "validation, automatically computes notice lifecycle statuses (UPCOMING, ACTIVE, EXPIRED), "
        "surfaces real-time warning indicators, and generates analytical charts and exportable reports."
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Core Capabilities")
        st.markdown(
            """
            - Automatic sequential Notice ID generation (`N001`, `N002`, ...)
            - Automatic date-driven status calculation (`ACTIVE`, `UPCOMING`, `EXPIRED`)
            - Defensive input validation with clear error feedback
            - Dual local persistence (`data/notices.csv` + `data/notices.json` backup)
            - Keyword search & multi-attribute filtering
            - Live warning indicators for expiring, expired, and critical notices
            - Real-time Matplotlib analytics & multi-format report exports
            """
        )
    with c2:
        st.markdown("### Project Team")
        st.markdown(
            """
            - **26MVCSMR0251** — Shaik Mohammad Akram
            - **26MVCSMR0252** — Shaik Naima Samreen
            - **26MVCSMR0253** — Shivakoti Mohan
            """
        )
        st.markdown("### Technology Stack")
        st.markdown("Python 3.10+ · Streamlit · Pandas · Matplotlib · CSV & JSON")


def main() -> None:
    try:
        notices, storage_warning = load_notices()
    except Exception as exc:
        st.error(f"Unexpected storage error: {exc}")
        notices = []
        storage_warning = None

    with st.sidebar:
        st.markdown("## NOTICE BOARD")
        st.caption("Smart Local Notice Management")
        page = st.radio(
            "Navigation",
            options=[
                "Dashboard",
                "Add Notice",
                "View Notices",
                "Search & Filter",
                "Analytics",
                "Reports & Export",
                "About Project",
            ],
        )
        st.divider()
        st.caption(f"Today's Date: {format_date(date.today())}")
        st.caption(f"Stored Notices: {len(notices)}")

        if st.button("Load Demo Data", use_container_width=True):
            ok, msg, _ = load_demo_data(overwrite=False)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    if storage_warning:
        st.warning(storage_warning)

    if page == "Dashboard":
        render_dashboard(notices)
    elif page == "Add Notice":
        render_add_notice(notices)
    elif page == "View Notices":
        render_view_notices(notices)
    elif page == "Search & Filter":
        render_search_filter(notices)
    elif page == "Analytics":
        render_analytics(notices)
    elif page == "Reports & Export":
        render_reports_export(notices)
    elif page == "About Project":
        render_about_project()

    render_footer()


if __name__ == "__main__":
    main()

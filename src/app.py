from __future__ import annotations

from pathlib import Path
import os


os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from build_dashboard import (
    RAW_DIR,
    build_churn_report,
    build_feature_adoption_report,
    build_monthly_report,
    build_weekly_report,
    load_data,
)
from postgres_utils import database_is_ready, load_data_from_postgres


st.set_page_config(
    page_title="LexInsights Usage Tracker",
    page_icon="⚖️",
    layout="wide",
)


def csv_data_exists() -> bool:
    required_files = [
        RAW_DIR / "users.csv",
        RAW_DIR / "cases.csv",
        RAW_DIR / "sessions.csv",
        RAW_DIR / "feature_events.csv",
    ]
    return all(path.exists() for path in required_files)


@st.cache_data(show_spinner=False)
def get_data(source: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if source == "PostgreSQL":
        return load_data_from_postgres()
    return load_data()


def prepare_filtered_frames(
    users: pd.DataFrame,
    cases: pd.DataFrame,
    sessions: pd.DataFrame,
    feature_events: pd.DataFrame,
    selected_segments: list[str],
    selected_practice_areas: list[str],
    selected_features: list[str],
    date_range: tuple[pd.Timestamp, pd.Timestamp],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    filtered_users = users[
        users["segment"].isin(selected_segments) & users["practice_area"].isin(selected_practice_areas)
    ]
    filtered_cases = cases[cases["practice_area"].isin(selected_practice_areas)]
    filtered_sessions = sessions[
        sessions["user_id"].isin(filtered_users["user_id"])
        & sessions["primary_feature"].isin(selected_features)
        & sessions["session_start"].between(date_range[0], date_range[1] + pd.Timedelta(days=1) - pd.Timedelta(seconds=1))
    ]
    filtered_events = feature_events[
        feature_events["user_id"].isin(filtered_users["user_id"])
        & feature_events["session_id"].isin(filtered_sessions["session_id"])
        & feature_events["feature_name"].isin(selected_features)
    ]
    return filtered_users, filtered_cases, filtered_sessions, filtered_events


def render_metric_row(sessions: pd.DataFrame, feature_events: pd.DataFrame, churn: pd.DataFrame) -> None:
    total_sessions = int(len(sessions))
    active_users = int(sessions["user_id"].nunique()) if not sessions.empty else 0
    avg_engagement = round(float(sessions["engagement_score"].mean()), 1) if not sessions.empty else 0.0
    search_events = int((feature_events["action_type"] == "search").sum()) if not feature_events.empty else 0
    high_risk = int((churn["churn_risk"] == "high_risk").sum()) if not churn.empty else 0

    cols = st.columns(5)
    cols[0].metric("Sessions", f"{total_sessions:,}")
    cols[1].metric("Active Users", f"{active_users:,}")
    cols[2].metric("Avg Engagement", f"{avg_engagement}")
    cols[3].metric("Search Events", f"{search_events:,}")
    cols[4].metric("High-Risk Users", f"{high_risk:,}")


def build_search_chart(feature_events: pd.DataFrame, cases: pd.DataFrame) -> go.Figure:
    search_patterns = (
        feature_events[feature_events["action_type"] == "search"]
        .merge(cases[["case_id", "case_name"]], on="case_id", how="left")
        .groupby(["search_target_type", "searched_entity", "case_name"], as_index=False)
        .agg(search_events=("event_id", "count"))
        .sort_values("search_events", ascending=False)
        .head(15)
    )
    if search_patterns.empty:
        return go.Figure()
    return px.bar(
        search_patterns,
        x="searched_entity",
        y="search_events",
        color="search_target_type",
        hover_data=["case_name"],
        title="Top Judge and Lawyer Searches",
        barmode="group",
        color_discrete_sequence=["#0b4f6c", "#ff7c43"],
    )


def build_adoption_chart(users: pd.DataFrame, feature_events: pd.DataFrame) -> go.Figure:
    adoption = build_feature_adoption_report(users, feature_events)
    if adoption.empty:
        return go.Figure()
    fig = px.bar(
        adoption,
        x="feature_name",
        y="adoption_rate_pct",
        text="adoption_rate_pct",
        title="Motion Analytics vs Docket Search Adoption",
        color="feature_name",
        color_discrete_sequence=["#58508d", "#ffa600"],
    )
    fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside", showlegend=False)
    return fig


def build_segment_chart(users: pd.DataFrame, sessions: pd.DataFrame) -> go.Figure:
    if sessions.empty:
        return go.Figure()
    segment_usage = (
        sessions.merge(users[["user_id", "segment"]], on="user_id", how="left")
        .groupby("segment", as_index=False)
        .agg(total_sessions=("session_id", "count"), avg_engagement=("engagement_score", "mean"))
    )
    return px.scatter(
        segment_usage,
        x="total_sessions",
        y="avg_engagement",
        size="total_sessions",
        color="segment",
        title="Segment Usage and Engagement",
        color_discrete_sequence=["#003f5c", "#7a5195", "#ef5675", "#ffa600"],
    )


def build_weekly_chart(sessions: pd.DataFrame) -> go.Figure:
    weekly = build_weekly_report(sessions)
    if weekly.empty:
        return go.Figure()
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(x=weekly["week_start"], y=weekly["sessions"], name="Sessions", line=dict(color="#20639b", width=3)),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=weekly["week_start"],
            y=weekly["avg_engagement_score"],
            name="Avg Engagement",
            line=dict(color="#ed553b", width=3),
        ),
        secondary_y=True,
    )
    fig.update_layout(title="Weekly Usage Trend", template="plotly_white")
    fig.update_yaxes(title_text="Sessions", secondary_y=False)
    fig.update_yaxes(title_text="Engagement", secondary_y=True)
    return fig


def build_monthly_chart(sessions: pd.DataFrame, feature_events: pd.DataFrame) -> go.Figure:
    monthly = build_monthly_report(sessions, feature_events)
    if monthly.empty:
        return go.Figure()
    monthly_focus = monthly.pivot_table(index="month_start", columns="feature_name", values="feature_events", fill_value=0)
    return px.area(
        monthly_focus.reset_index(),
        x="month_start",
        y=list(monthly_focus.columns),
        title="Monthly Feature Mix",
        color_discrete_sequence=["#2f4b7c", "#665191", "#a05195", "#d45087", "#f95d6a", "#ff7c43"],
    )


def build_churn_chart(churn: pd.DataFrame) -> go.Figure:
    if churn.empty:
        return go.Figure()
    churn_distribution = churn.groupby("churn_risk", as_index=False).agg(users=("user_id", "count"))
    return px.pie(
        churn_distribution,
        values="users",
        names="churn_risk",
        title="Churn Risk Distribution",
        color_discrete_sequence=["#bc5090", "#ff6361", "#58508d", "#ffa600"],
    )


def render_tables(
    users: pd.DataFrame,
    feature_events: pd.DataFrame,
    sessions: pd.DataFrame,
    churn: pd.DataFrame,
) -> None:
    top_searches = (
        feature_events[feature_events["action_type"] == "search"]
        .groupby(["search_target_type", "searched_entity"], as_index=False)
        .agg(search_events=("event_id", "count"))
        .sort_values("search_events", ascending=False)
        .head(10)
    )
    segment_rollup = (
        sessions.merge(users[["user_id", "segment"]], on="user_id", how="left")
        .groupby("segment", as_index=False)
        .agg(total_sessions=("session_id", "count"), avg_engagement=("engagement_score", "mean"))
        .sort_values("total_sessions", ascending=False)
    )
    churn_table = churn[churn["churn_risk"].isin(["high_risk", "at_risk"])].copy()
    churn_table = churn_table.sort_values(["churn_risk", "login_change_pct"]).head(20)

    left, right = st.columns(2)
    with left:
        st.subheader("Top Searches")
        st.dataframe(top_searches, use_container_width=True, hide_index=True)
        st.subheader("Segment Rollup")
        st.dataframe(segment_rollup.round(2), use_container_width=True, hide_index=True)
    with right:
        st.subheader("Churn Watchlist")
        st.dataframe(
            churn_table[["user_name", "segment", "recent_logins", "prior_logins", "login_change_pct", "churn_risk"]],
            use_container_width=True,
            hide_index=True,
        )


def main() -> None:
    st.title("LexInsights Usage Tracker")
    st.caption("Interactive legal product analytics for judge search, lawyer search, feature adoption, churn, and recurring reporting.")

    with st.sidebar:
        st.header("Data Source")
        data_source = st.radio("Run mode", ["CSV", "PostgreSQL"], index=0)
        if data_source == "CSV":
            if not csv_data_exists():
                st.error("No generated CSV data was found. Run src/run_pipeline.py or scripts/bootstrap_demo.ps1 first.")
                return
        else:
            if not database_is_ready():
                st.error("PostgreSQL tables are not available. Run src/load_postgres.py after setting the PostgreSQL environment variables.")
                return

    users, cases, sessions, feature_events = get_data(data_source)
    min_date = sessions["session_start"].min().normalize()
    max_date = sessions["session_start"].max().normalize()

    with st.sidebar:
        st.header("Filters")
        selected_segments = st.multiselect(
            "User segments",
            sorted(users["segment"].unique().tolist()),
            default=sorted(users["segment"].unique().tolist()),
        )
        selected_practice_areas = st.multiselect(
            "Practice areas",
            sorted(users["practice_area"].unique().tolist()),
            default=sorted(users["practice_area"].unique().tolist()),
        )
        selected_features = st.multiselect(
            "Primary features",
            sorted(sessions["primary_feature"].unique().tolist()),
            default=sorted(sessions["primary_feature"].unique().tolist()),
        )
        date_range = st.date_input(
            "Session date range",
            value=(min_date.to_pydatetime(), max_date.to_pydatetime()),
            min_value=min_date.to_pydatetime(),
            max_value=max_date.to_pydatetime(),
        )
        if st.button("Reload data"):
            st.cache_data.clear()
            st.rerun()

    if len(date_range) != 2 or not selected_segments or not selected_practice_areas or not selected_features:
        st.warning("Select at least one segment, practice area, feature, and a full date range.")
        return

    filtered_users, filtered_cases, filtered_sessions, filtered_events = prepare_filtered_frames(
        users,
        cases,
        sessions,
        feature_events,
        selected_segments,
        selected_practice_areas,
        selected_features,
        (pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])),
    )

    if filtered_sessions.empty:
        st.warning("The current filter combination returned no sessions.")
        return

    churn = build_churn_report(filtered_users, filtered_sessions)
    render_metric_row(filtered_sessions, filtered_events, churn)

    top_left, top_right = st.columns(2)
    with top_left:
        st.plotly_chart(build_search_chart(filtered_events, filtered_cases), use_container_width=True)
    with top_right:
        st.plotly_chart(build_adoption_chart(filtered_users, filtered_events), use_container_width=True)

    mid_left, mid_right = st.columns(2)
    with mid_left:
        st.plotly_chart(build_segment_chart(filtered_users, filtered_sessions), use_container_width=True)
    with mid_right:
        st.plotly_chart(build_churn_chart(churn), use_container_width=True)

    bottom_left, bottom_right = st.columns(2)
    with bottom_left:
        st.plotly_chart(build_weekly_chart(filtered_sessions), use_container_width=True)
    with bottom_right:
        st.plotly_chart(build_monthly_chart(filtered_sessions, filtered_events), use_container_width=True)

    render_tables(filtered_users, filtered_events, filtered_sessions, churn)

    st.subheader("Report Downloads")
    report_col1, report_col2, report_col3 = st.columns(3)
    with report_col1:
        st.download_button(
            label="Download Weekly Usage CSV",
            data=build_weekly_report(filtered_sessions).to_csv(index=False),
            file_name="weekly_usage_report.csv",
            mime="text/csv",
        )
    with report_col2:
        st.download_button(
            label="Download Monthly Usage CSV",
            data=build_monthly_report(filtered_sessions, filtered_events).to_csv(index=False),
            file_name="monthly_usage_report.csv",
            mime="text/csv",
        )
    with report_col3:
        st.download_button(
            label="Download Churn Watchlist CSV",
            data=churn.to_csv(index=False),
            file_name="churn_risk_report.csv",
            mime="text/csv",
        )

    st.caption(f"Current data source: {data_source}")


if __name__ == "__main__":
    main()
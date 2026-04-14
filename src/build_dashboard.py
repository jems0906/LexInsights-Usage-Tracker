from __future__ import annotations

from pathlib import Path
import os
import re


os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.io import to_html
from plotly.subplots import make_subplots


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "outputs"
REPORTS_DIR = OUTPUT_DIR / "reports"


def normalize_plotly_html(chart_html: str) -> str:
  return re.sub(
    r'class="plotly-graph-div" style="height:100%; width:100%;"',
    'class="plotly-graph-div plotly-chart-host"',
    chart_html,
  )


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    users = pd.read_csv(RAW_DIR / "users.csv", parse_dates=["signup_date"])
    cases = pd.read_csv(RAW_DIR / "cases.csv", parse_dates=["filed_date"])
    sessions = pd.read_csv(
        RAW_DIR / "sessions.csv",
        parse_dates=["session_start", "session_end", "week_start", "month_start"],
    )
    feature_events = pd.read_csv(RAW_DIR / "feature_events.csv", parse_dates=["event_ts"])
    return users, cases, sessions, feature_events


def build_weekly_report(sessions: pd.DataFrame) -> pd.DataFrame:
    weekly = (
        sessions.groupby("week_start", as_index=False)
        .agg(
            sessions=("session_id", "count"),
            active_users=("user_id", "nunique"),
            avg_session_minutes=("session_minutes", "mean"),
            avg_engagement_score=("engagement_score", "mean"),
        )
        .sort_values("week_start")
    )
    weekly["avg_session_minutes"] = weekly["avg_session_minutes"].round(2)
    weekly["avg_engagement_score"] = weekly["avg_engagement_score"].round(2)
    return weekly


def build_monthly_report(sessions: pd.DataFrame, feature_events: pd.DataFrame) -> pd.DataFrame:
    month_map = sessions[["session_id", "month_start"]]
    monthly = (
        feature_events.merge(month_map, on="session_id", how="left")
        .groupby(["month_start", "feature_name"], as_index=False)
        .agg(feature_events=("event_id", "count"), active_users=("user_id", "nunique"))
        .sort_values(["month_start", "feature_events"], ascending=[True, False])
    )
    return monthly


def build_feature_adoption_report(users: pd.DataFrame, feature_events: pd.DataFrame) -> pd.DataFrame:
    adoption = (
        feature_events[feature_events["feature_name"].isin(["motion_analytics", "docket_search"])]
        .groupby("feature_name", as_index=False)
        .agg(adopting_users=("user_id", "nunique"), total_events=("event_id", "count"))
    )
    adoption["adoption_rate_pct"] = (adoption["adopting_users"] / len(users) * 100).round(2)
    return adoption.sort_values("adoption_rate_pct", ascending=False)


def build_churn_report(users: pd.DataFrame, sessions: pd.DataFrame) -> pd.DataFrame:
    max_date = sessions["session_start"].max().normalize()
    recent_start = max_date - pd.Timedelta(days=29)
    prior_start = recent_start - pd.Timedelta(days=30)

    recent = sessions[sessions["session_start"] >= recent_start]
    prior = sessions[(sessions["session_start"] >= prior_start) & (sessions["session_start"] < recent_start)]

    recent_agg = recent.groupby("user_id", as_index=False).agg(
        recent_logins=("session_id", "count"),
        recent_engagement=("engagement_score", "mean"),
    )
    prior_agg = prior.groupby("user_id", as_index=False).agg(
        prior_logins=("session_id", "count"),
        prior_engagement=("engagement_score", "mean"),
    )

    churn = (
        users[["user_id", "user_name", "segment"]]
        .merge(recent_agg, on="user_id", how="left")
        .merge(prior_agg, on="user_id", how="left")
        .fillna({"recent_logins": 0, "prior_logins": 0, "recent_engagement": 0, "prior_engagement": 0})
    )
    churn["login_change_pct"] = churn.apply(
        lambda row: 0
        if row["prior_logins"] == 0
        else round(((row["recent_logins"] - row["prior_logins"]) / row["prior_logins"]) * 100, 2),
        axis=1,
    )
    churn["engagement_change"] = (churn["recent_engagement"] - churn["prior_engagement"]).round(2)
    churn["churn_risk"] = churn.apply(classify_churn, axis=1)
    return churn.sort_values(["churn_risk", "login_change_pct", "recent_logins"], ascending=[True, True, True])


def classify_churn(row: pd.Series) -> str:
    if row["prior_logins"] >= 4 and row["recent_logins"] == 0:
        return "high_risk"
    if row["prior_logins"] >= 2 and row["recent_logins"] / max(row["prior_logins"], 1) < 0.5:
        return "at_risk"
    if row["recent_logins"] == 0 and row["prior_logins"] == 0:
        return "inactive"
    return "stable"


def write_reports(weekly: pd.DataFrame, monthly: pd.DataFrame, adoption: pd.DataFrame, churn: pd.DataFrame) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    weekly.to_csv(REPORTS_DIR / "weekly_usage_report.csv", index=False)
    monthly.to_csv(REPORTS_DIR / "monthly_usage_report.csv", index=False)
    adoption.to_csv(REPORTS_DIR / "feature_adoption_report.csv", index=False)
    churn.to_csv(REPORTS_DIR / "churn_risk_report.csv", index=False)


def write_executive_summary(
  users: pd.DataFrame,
  cases: pd.DataFrame,
  sessions: pd.DataFrame,
  feature_events: pd.DataFrame,
  weekly: pd.DataFrame,
  monthly: pd.DataFrame,
  adoption: pd.DataFrame,
  churn: pd.DataFrame,
) -> None:
  top_searches = (
    feature_events[feature_events["action_type"] == "search"]
    .groupby(["search_target_type", "searched_entity"], as_index=False)
    .agg(search_events=("event_id", "count"))
    .sort_values("search_events", ascending=False)
    .head(5)
  )
  segment_summary = (
    sessions.merge(users[["user_id", "segment"]], on="user_id", how="left")
    .groupby("segment", as_index=False)
    .agg(total_sessions=("session_id", "count"), avg_engagement=("engagement_score", "mean"))
    .sort_values("total_sessions", ascending=False)
  )
  monthly_totals = (
    monthly.groupby("month_start", as_index=False)
    .agg(feature_events=("feature_events", "sum"), active_users=("active_users", "sum"))
    .sort_values("month_start")
  )
  churn_counts = churn.groupby("churn_risk", as_index=False).agg(users=("user_id", "count")).sort_values("users", ascending=False)

  lines = [
    "# LexInsights Usage Tracker Executive Summary",
    "",
    "## Snapshot",
    f"- Users: {len(users):,}",
    f"- Cases: {len(cases):,}",
    f"- Sessions: {len(sessions):,}",
    f"- Feature events: {len(feature_events):,}",
    f"- Weekly reporting periods: {len(weekly):,}",
    f"- Monthly reporting periods: {monthly['month_start'].nunique():,}",
    "",
    "## Feature adoption",
  ]

  for _, row in adoption.iterrows():
    lines.append(
      f"- {row['feature_name']}: {int(row['adopting_users']):,} adopting users ({row['adoption_rate_pct']:.2f}%), {int(row['total_events']):,} events"
    )

  lines.extend(["", "## Top search patterns"])
  for _, row in top_searches.iterrows():
    lines.append(
      f"- {row['search_target_type'] or 'other'} search for {row['searched_entity']}: {int(row['search_events']):,} events"
    )

  lines.extend(["", "## Segment engagement"])
  for _, row in segment_summary.iterrows():
    lines.append(
      f"- {row['segment']}: {int(row['total_sessions']):,} sessions, average engagement {row['avg_engagement']:.2f}"
    )

  lines.extend(["", "## Churn distribution"])
  for _, row in churn_counts.iterrows():
    lines.append(f"- {row['churn_risk']}: {int(row['users']):,} users")

  if not monthly_totals.empty:
    latest_month = monthly_totals.iloc[-1]
    lines.extend(
      [
        "",
        "## Latest monthly activity",
        f"- Month start: {latest_month['month_start'].date().isoformat()}",
        f"- Feature events: {int(latest_month['feature_events']):,}",
        f"- Active user-feature pairs: {int(latest_month['active_users']):,}",
      ]
    )

  (REPORTS_DIR / "executive_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_summary_cards(users: pd.DataFrame, sessions: pd.DataFrame, feature_events: pd.DataFrame, churn: pd.DataFrame) -> str:
    total_sessions = len(sessions)
    active_users = sessions["user_id"].nunique()
    average_engagement = round(sessions["engagement_score"].mean(), 1)
    high_risk_users = int((churn["churn_risk"] == "high_risk").sum())
    total_searches = int(feature_events[feature_events["action_type"] == "search"].shape[0])
    total_organizations = users["organization"].nunique()

    cards = [
        ("Sessions", f"{total_sessions:,}"),
        ("Active Users", f"{active_users:,}"),
        ("Average Engagement", f"{average_engagement}"),
        ("High-Risk Users", f"{high_risk_users}"),
        ("Search Events", f"{total_searches:,}"),
        ("Organizations", f"{total_organizations}"),
    ]
    card_markup = "".join(
        f'<div class="card"><div class="card-label">{label}</div><div class="card-value">{value}</div></div>'
        for label, value in cards
    )
    return f'<section class="cards">{card_markup}</section>'


def build_charts(users: pd.DataFrame, cases: pd.DataFrame, sessions: pd.DataFrame, feature_events: pd.DataFrame, weekly: pd.DataFrame, monthly: pd.DataFrame, adoption: pd.DataFrame, churn: pd.DataFrame) -> list[str]:
    search_patterns = (
        feature_events[feature_events["action_type"] == "search"]
        .merge(cases[["case_id", "case_name"]], on="case_id", how="left")
        .groupby(["search_target_type", "searched_entity", "case_name"], as_index=False)
        .agg(search_events=("event_id", "count"))
        .sort_values("search_events", ascending=False)
        .head(15)
    )
    fig_search = px.bar(
        search_patterns,
        x="searched_entity",
        y="search_events",
        color="search_target_type",
        hover_data=["case_name"],
        title="Top Judge and Lawyer Searches Across Cases",
        barmode="group",
        color_discrete_sequence=["#004c6d", "#ff7c43"],
    )

    fig_adoption = px.bar(
        adoption,
        x="feature_name",
        y="adoption_rate_pct",
        text="adoption_rate_pct",
        title="Feature Adoption Rate",
        color="feature_name",
        color_discrete_sequence=["#665191", "#ffa600"],
    )
    fig_adoption.update_traces(texttemplate="%{text:.2f}%", textposition="outside", showlegend=False)

    segment_usage = (
        sessions.merge(users[["user_id", "segment"]], on="user_id", how="left")
        .groupby("segment", as_index=False)
        .agg(total_sessions=("session_id", "count"), avg_engagement=("engagement_score", "mean"))
    )
    fig_segment = px.scatter(
        segment_usage,
        x="total_sessions",
        y="avg_engagement",
        size="total_sessions",
        color="segment",
        title="User Segmentation by Session Volume and Engagement",
        color_discrete_sequence=["#003f5c", "#7a5195", "#ef5675", "#ffa600"],
    )

    weekly_fig = make_subplots(specs=[[{"secondary_y": True}]])
    weekly_fig.add_trace(
        go.Scatter(x=weekly["week_start"], y=weekly["sessions"], name="Sessions", line=dict(color="#20639b", width=3)),
        secondary_y=False,
    )
    weekly_fig.add_trace(
        go.Scatter(x=weekly["week_start"], y=weekly["avg_engagement_score"], name="Avg Engagement", line=dict(color="#ed553b", width=3)),
        secondary_y=True,
    )
    weekly_fig.update_layout(title="Weekly Usage Trend", template="plotly_white")
    weekly_fig.update_yaxes(title_text="Sessions", secondary_y=False)
    weekly_fig.update_yaxes(title_text="Engagement", secondary_y=True)

    monthly_focus = monthly.pivot_table(index="month_start", columns="feature_name", values="feature_events", fill_value=0)
    fig_monthly = px.area(
        monthly_focus.reset_index(),
        x="month_start",
        y=list(monthly_focus.columns),
        title="Monthly Feature Mix",
        color_discrete_sequence=["#2f4b7c", "#665191", "#a05195", "#d45087", "#f95d6a", "#ff7c43"],
    )

    churn_distribution = churn.groupby("churn_risk", as_index=False).agg(users=("user_id", "count"))
    fig_churn = px.pie(
        churn_distribution,
        values="users",
        names="churn_risk",
        title="Churn Risk Distribution",
        color_discrete_sequence=["#bc5090", "#ff6361", "#58508d", "#ffa600"],
    )

    return [
      normalize_plotly_html(to_html(fig_search, full_html=False, include_plotlyjs="cdn")),
      normalize_plotly_html(to_html(fig_adoption, full_html=False, include_plotlyjs=False)),
      normalize_plotly_html(to_html(fig_segment, full_html=False, include_plotlyjs=False)),
      normalize_plotly_html(to_html(weekly_fig, full_html=False, include_plotlyjs=False)),
      normalize_plotly_html(to_html(fig_monthly, full_html=False, include_plotlyjs=False)),
      normalize_plotly_html(to_html(fig_churn, full_html=False, include_plotlyjs=False)),
    ]


def render_dashboard(summary_cards: str, chart_html: list[str]) -> str:
    chart_sections = "".join(f'<section class="chart-panel">{chart}</section>' for chart in chart_html)
    return f"""
<!DOCTYPE html>
<html lang=\"en\">
<head>
  <meta charset=\"UTF-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
  <title>LexInsights Usage Tracker</title>
  <style>
    :root {{
      --bg: #f3efe7;
      --panel: rgba(255, 255, 255, 0.92);
      --ink: #1f2a37;
      --muted: #52606d;
      --accent: #9a3412;
      --accent-soft: #f59e0b;
      --border: rgba(82, 96, 109, 0.16);
      --shadow: 0 18px 45px rgba(31, 42, 55, 0.12);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Georgia, Cambria, "Times New Roman", serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(245, 158, 11, 0.15), transparent 32%),
        radial-gradient(circle at top right, rgba(154, 52, 18, 0.1), transparent 28%),
        linear-gradient(180deg, #fcfaf6 0%, var(--bg) 100%);
      min-height: 100vh;
    }}
    .shell {{
      max-width: 1360px;
      margin: 0 auto;
      padding: 40px 24px 56px;
    }}
    .hero {{
      padding: 28px 32px;
      border: 1px solid var(--border);
      border-radius: 24px;
      background: linear-gradient(135deg, rgba(255,255,255,0.96), rgba(255,244,230,0.92));
      box-shadow: var(--shadow);
    }}
    .eyebrow {{
      text-transform: uppercase;
      letter-spacing: 0.18em;
      font-size: 12px;
      color: var(--accent);
      margin-bottom: 12px;
    }}
    h1 {{
      margin: 0;
      font-size: clamp(2rem, 4vw, 3.8rem);
      line-height: 1.04;
    }}
    .hero p {{
      max-width: 780px;
      font-size: 1.05rem;
      color: var(--muted);
      line-height: 1.7;
      margin: 18px 0 0;
    }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 16px;
      margin: 26px 0 32px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 18px;
      box-shadow: var(--shadow);
    }}
    .card-label {{
      color: var(--muted);
      font-size: 0.86rem;
      margin-bottom: 8px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }}
    .card-value {{
      font-size: 2rem;
      font-weight: 700;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
      gap: 20px;
    }}
    .chart-panel {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 22px;
      box-shadow: var(--shadow);
      padding: 14px;
      overflow: hidden;
      animation: rise 0.55s ease both;
    }}
    .plotly-chart-host {{
      width: 100%;
      height: 100%;
    }}
    @keyframes rise {{
      from {{ opacity: 0; transform: translateY(12px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    @media (max-width: 640px) {{
      .shell {{ padding: 24px 14px 40px; }}
      .hero {{ padding: 22px 18px; }}
      .grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <main class=\"shell\">
    <section class=\"hero\">
      <div class=\"eyebrow\">Legal Product Analytics</div>
      <h1>LexInsights Usage Tracker</h1>
      <p>
        A mock usage analytics dashboard for a litigation intelligence platform, tracking judge and lawyer search behavior,
        feature adoption, segment-level engagement, churn signals, and recurring reporting rhythms.
      </p>
    </section>
    {summary_cards}
    <div class=\"grid\">{chart_sections}</div>
  </main>
</body>
</html>
"""


def main() -> None:
    users, cases, sessions, feature_events = load_data()
    weekly = build_weekly_report(sessions)
    monthly = build_monthly_report(sessions, feature_events)
    adoption = build_feature_adoption_report(users, feature_events)
    churn = build_churn_report(users, sessions)

    write_reports(weekly, monthly, adoption, churn)
    write_executive_summary(users, cases, sessions, feature_events, weekly, monthly, adoption, churn)
    summary_cards = build_summary_cards(users, sessions, feature_events, churn)
    chart_html = build_charts(users, cases, sessions, feature_events, weekly, monthly, adoption, churn)
    dashboard_html = render_dashboard(summary_cards, chart_html)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "dashboard.html").write_text(dashboard_html, encoding="utf-8")
    print(f"Dashboard written to {OUTPUT_DIR / 'dashboard.html'}")


if __name__ == "__main__":
    main()
from __future__ import annotations

from pathlib import Path
import random

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "outputs"
REPORTS_DIR = OUTPUT_DIR / "reports"

RANDOM_SEED = 42
SESSION_COUNT = 10_000
USER_COUNT = 1_200
CASE_COUNT = 650


def ensure_directories() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def weighted_choice(options: list[str], weights: list[float], count: int) -> list[str]:
    return random.choices(options, weights=weights, k=count)


def generate_users() -> pd.DataFrame:
    first_names = [
        "Avery", "Jordan", "Taylor", "Cameron", "Riley", "Morgan", "Hayden", "Alex",
        "Blake", "Parker", "Rowan", "Casey", "Drew", "Skyler", "Quinn", "Logan",
    ]
    last_names = [
        "Bennett", "Carson", "Donovan", "Ellis", "Finch", "Griffin", "Hayes", "Jordan",
        "Kendall", "Maddox", "Nolan", "Prescott", "Sawyer", "Turner", "Walker", "York",
    ]
    segments = ["Solo Practitioner", "Boutique Firm", "Midsize Firm", "BigLaw"]
    segment_weights = [0.28, 0.24, 0.25, 0.23]
    roles = ["Partner", "Associate", "Litigation Support", "Research Attorney"]
    role_weights = [0.27, 0.39, 0.17, 0.17]
    practice_areas = ["IP", "Antitrust", "Employment", "Commercial", "Securities", "Healthcare"]
    regions = ["West", "South", "Midwest", "Northeast"]
    activity_profiles = ["power", "steady", "at_risk", "seasonal"]
    activity_weights = [0.2, 0.46, 0.22, 0.12]

    segment_values = weighted_choice(segments, segment_weights, USER_COUNT)
    role_values = weighted_choice(roles, role_weights, USER_COUNT)
    practice_values = weighted_choice(practice_areas, [1, 1, 1, 1, 1, 1], USER_COUNT)
    region_values = weighted_choice(regions, [1, 1, 1, 1], USER_COUNT)
    profile_values = weighted_choice(activity_profiles, activity_weights, USER_COUNT)

    organizations = {
        "Solo Practitioner": "Solo Office",
        "Boutique Firm": "Boutique Legal Group",
        "Midsize Firm": "Regional Counsel LLP",
        "BigLaw": "Global Litigation Partners",
    }

    signup_dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(
        np.random.randint(0, 720, USER_COUNT), unit="D"
    )

    records = []
    for index in range(USER_COUNT):
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        segment = segment_values[index]
        records.append(
            {
                "user_id": f"U{index + 1:04d}",
                "user_name": f"{first_name} {last_name}",
                "organization": organizations[segment],
                "segment": segment,
                "role_type": role_values[index],
                "practice_area": practice_values[index],
                "region": region_values[index],
                "signup_date": signup_dates[index].date().isoformat(),
                "activity_profile": profile_values[index],
            }
        )

    return pd.DataFrame(records)


def generate_cases() -> pd.DataFrame:
    judges = [
        "Hon. Elena Park", "Hon. Marcus Hale", "Hon. Priya Raman", "Hon. Daniel Ortiz",
        "Hon. Vivian Chen", "Hon. Samuel Brooks", "Hon. Nina Flores", "Hon. Caleb Warren",
    ]
    lawyers = [
        "Harper Quinn", "Elliot Vega", "Naomi Hart", "Julian Cross", "Lena Brooks", "Micah Stone",
        "Audrey Lane", "Theo Mercer", "Sadie Blair", "Owen Price", "Mila Cortez", "Isaac Wells",
    ]
    courts = [
        "N.D. California", "S.D. New York", "D. Delaware", "C.D. California",
        "N.D. Illinois", "E.D. Texas", "D. Massachusetts",
    ]
    practice_areas = ["IP", "Antitrust", "Employment", "Commercial", "Securities", "Healthcare"]
    statuses = ["Open", "Closed", "Pending Motion", "In Discovery"]

    filed_dates = pd.to_datetime("2024-06-01") + pd.to_timedelta(
        np.random.randint(0, 620, CASE_COUNT), unit="D"
    )

    records = []
    for index in range(CASE_COUNT):
        practice_area = random.choice(practice_areas)
        records.append(
            {
                "case_id": f"C{index + 1:04d}",
                "case_name": f"{practice_area} Matter {index + 1:04d}",
                "court": random.choice(courts),
                "practice_area": practice_area,
                "judge_name": random.choice(judges),
                "lead_lawyer_name": random.choice(lawyers),
                "filed_date": filed_dates[index].date().isoformat(),
                "status": random.choice(statuses),
            }
        )

    return pd.DataFrame(records)


def session_date_offset(profile: str) -> int:
    if profile == "power":
        return int(np.random.beta(2, 5) * 180)
    if profile == "steady":
        return int(np.random.beta(2.5, 2.5) * 180)
    if profile == "at_risk":
        return int(np.random.beta(5, 2) * 180)
    return int(np.random.beta(1.3, 1.8) * 180)


def generate_sessions(users: pd.DataFrame) -> pd.DataFrame:
    feature_pool = ["judge_search", "lawyer_search", "motion_analytics", "docket_search", "alerts", "report_export"]
    feature_weights = [0.2, 0.18, 0.2, 0.24, 0.1, 0.08]
    end_date = pd.Timestamp("2026-04-14")
    records = []

    sampled_users = users.sample(n=SESSION_COUNT, replace=True, random_state=RANDOM_SEED).reset_index(drop=True)
    for index, user in sampled_users.iterrows():
        offset_days = session_date_offset(user["activity_profile"])
        session_start = end_date - pd.to_timedelta(offset_days, unit="D")
        session_start += pd.to_timedelta(np.random.randint(7, 22), unit="h")
        session_start += pd.to_timedelta(np.random.randint(0, 60), unit="m")

        segment = user["segment"]
        segment_boost = {
            "Solo Practitioner": 0.9,
            "Boutique Firm": 1.0,
            "Midsize Firm": 1.08,
            "BigLaw": 1.18,
        }[segment]
        searches_count = max(1, int(np.random.poisson(4 * segment_boost)))
        documents_viewed = max(1, int(np.random.poisson(6 * segment_boost)))
        session_minutes = round(max(6, np.random.normal(18 * segment_boost, 6)), 2)
        engagement_score = round(min(100, max(22, 42 + searches_count * 4 + documents_viewed * 2 + session_minutes * 0.45)), 2)
        primary_feature = random.choices(feature_pool, weights=feature_weights, k=1)[0]
        session_end = session_start + pd.to_timedelta(session_minutes, unit="m")

        records.append(
            {
                "session_id": f"S{index + 1:05d}",
                "user_id": user["user_id"],
                "session_start": session_start.isoformat(),
                "session_end": session_end.isoformat(),
                "session_minutes": session_minutes,
                "searches_count": searches_count,
                "documents_viewed": documents_viewed,
                "engagement_score": engagement_score,
                "primary_feature": primary_feature,
                "week_start": (session_start - pd.to_timedelta(session_start.weekday(), unit="D")).date().isoformat(),
                "month_start": session_start.to_period("M").to_timestamp().date().isoformat(),
            }
        )

    sessions = pd.DataFrame(records).sort_values("session_start").reset_index(drop=True)
    return sessions


def generate_feature_events(users: pd.DataFrame, cases: pd.DataFrame, sessions: pd.DataFrame) -> pd.DataFrame:
    feature_map = {
        "judge_search": ["search", "open_profile"],
        "lawyer_search": ["search", "compare_counsel"],
        "motion_analytics": ["view_motion_trends", "filter_outcomes"],
        "docket_search": ["search", "open_docket"],
        "alerts": ["create_alert", "edit_alert"],
        "report_export": ["export_pdf", "share_report"],
    }
    judges = sorted(cases["judge_name"].unique().tolist())
    lawyers = sorted(cases["lead_lawyer_name"].unique().tolist())
    case_ids = cases["case_id"].tolist()

    user_lookup = users.set_index("user_id")
    records = []
    event_index = 1

    for _, session in sessions.iterrows():
        primary_feature = session["primary_feature"]
        user = user_lookup.loc[session["user_id"]]
        event_count = np.random.randint(2, 6)
        features_for_session = random.choices(
            population=[primary_feature, "motion_analytics", "docket_search", "judge_search", "lawyer_search"],
            weights=[0.45, 0.18, 0.18, 0.11, 0.08],
            k=event_count,
        )

        for step, feature_name in enumerate(features_for_session):
            action_type = random.choice(feature_map[feature_name])
            event_ts = pd.Timestamp(session["session_start"]) + pd.to_timedelta(step * np.random.randint(2, 7), unit="m")
            case_id = random.choice(case_ids)
            search_target_type = None
            searched_entity = None

            if feature_name == "judge_search":
                action_type = "search"
                search_target_type = "judge"
                searched_entity = random.choice(judges)
            elif feature_name == "lawyer_search":
                action_type = "search"
                search_target_type = "lawyer"
                searched_entity = random.choice(lawyers)
            elif feature_name == "docket_search" and action_type == "search":
                search_target_type = random.choice(["case", "judge"])
                searched_entity = random.choice(judges if search_target_type == "judge" else case_ids)

            dwell_seconds = int(max(15, np.random.normal(90, 28)))
            result_count = int(max(1, np.random.normal(18, 7)))
            if user["segment"] == "BigLaw":
                result_count += 3

            records.append(
                {
                    "event_id": f"E{event_index:06d}",
                    "session_id": session["session_id"],
                    "user_id": session["user_id"],
                    "case_id": case_id,
                    "event_ts": event_ts.isoformat(),
                    "feature_name": feature_name,
                    "action_type": action_type,
                    "search_target_type": search_target_type,
                    "searched_entity": searched_entity,
                    "result_count": result_count,
                    "dwell_seconds": dwell_seconds,
                }
            )
            event_index += 1

    return pd.DataFrame(records)


def main() -> None:
    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)
    ensure_directories()

    users = generate_users()
    cases = generate_cases()
    sessions = generate_sessions(users)
    feature_events = generate_feature_events(users, cases, sessions)

    users.to_csv(RAW_DIR / "users.csv", index=False)
    cases.to_csv(RAW_DIR / "cases.csv", index=False)
    sessions.to_csv(RAW_DIR / "sessions.csv", index=False)
    feature_events.to_csv(RAW_DIR / "feature_events.csv", index=False)

    print(f"Generated {len(users)} users, {len(cases)} cases, {len(sessions)} sessions, and {len(feature_events)} events.")


if __name__ == "__main__":
    main()
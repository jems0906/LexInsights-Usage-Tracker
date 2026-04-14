-- Update the file paths for your local PostgreSQL environment before running.

COPY users (
    user_id,
    user_name,
    organization,
    segment,
    role_type,
    practice_area,
    region,
    signup_date,
    activity_profile
)
FROM 'C:/project/LexInsights Usage Tracker/data/raw/users.csv'
WITH (FORMAT csv, HEADER true);

COPY cases (
    case_id,
    case_name,
    court,
    practice_area,
    judge_name,
    lead_lawyer_name,
    filed_date,
    status
)
FROM 'C:/project/LexInsights Usage Tracker/data/raw/cases.csv'
WITH (FORMAT csv, HEADER true);

COPY sessions (
    session_id,
    user_id,
    session_start,
    session_end,
    session_minutes,
    searches_count,
    documents_viewed,
    engagement_score,
    primary_feature,
    week_start,
    month_start
)
FROM 'C:/project/LexInsights Usage Tracker/data/raw/sessions.csv'
WITH (FORMAT csv, HEADER true);

COPY feature_events (
    event_id,
    session_id,
    user_id,
    case_id,
    event_ts,
    feature_name,
    action_type,
    search_target_type,
    searched_entity,
    result_count,
    dwell_seconds
)
FROM 'C:/project/LexInsights Usage Tracker/data/raw/feature_events.csv'
WITH (FORMAT csv, HEADER true);
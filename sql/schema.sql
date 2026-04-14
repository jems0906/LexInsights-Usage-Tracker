CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    user_name TEXT NOT NULL,
    organization TEXT NOT NULL,
    segment TEXT NOT NULL,
    role_type TEXT NOT NULL,
    practice_area TEXT NOT NULL,
    region TEXT NOT NULL,
    signup_date DATE NOT NULL,
    activity_profile TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cases (
    case_id TEXT PRIMARY KEY,
    case_name TEXT NOT NULL,
    court TEXT NOT NULL,
    practice_area TEXT NOT NULL,
    judge_name TEXT NOT NULL,
    lead_lawyer_name TEXT NOT NULL,
    filed_date DATE NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(user_id),
    session_start TIMESTAMP NOT NULL,
    session_end TIMESTAMP NOT NULL,
    session_minutes NUMERIC(10, 2) NOT NULL,
    searches_count INTEGER NOT NULL,
    documents_viewed INTEGER NOT NULL,
    engagement_score NUMERIC(10, 2) NOT NULL,
    primary_feature TEXT NOT NULL,
    week_start DATE NOT NULL,
    month_start DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS feature_events (
    event_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(session_id),
    user_id TEXT NOT NULL REFERENCES users(user_id),
    case_id TEXT NOT NULL REFERENCES cases(case_id),
    event_ts TIMESTAMP NOT NULL,
    feature_name TEXT NOT NULL,
    action_type TEXT NOT NULL,
    search_target_type TEXT,
    searched_entity TEXT,
    result_count INTEGER NOT NULL,
    dwell_seconds INTEGER NOT NULL
);
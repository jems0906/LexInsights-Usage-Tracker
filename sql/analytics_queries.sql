-- 1. Judge and lawyer search patterns across cases.
SELECT
    fe.search_target_type,
    fe.searched_entity,
    c.case_name,
    COUNT(*) AS search_events,
    AVG(fe.result_count) AS avg_results
FROM feature_events fe
JOIN cases c ON c.case_id = fe.case_id
WHERE fe.action_type = 'search'
GROUP BY fe.search_target_type, fe.searched_entity, c.case_name
ORDER BY search_events DESC
LIMIT 25;

-- 2. Feature adoption comparison for motion analytics and docket search.
SELECT
    feature_name,
    COUNT(DISTINCT user_id) AS adopting_users,
    ROUND(100.0 * COUNT(DISTINCT user_id) / (SELECT COUNT(*) FROM users), 2) AS adoption_rate_pct,
    COUNT(*) AS total_events
FROM feature_events
WHERE feature_name IN ('motion_analytics', 'docket_search')
GROUP BY feature_name
ORDER BY adoption_rate_pct DESC;

-- 3. Segment usage profile.
SELECT
    u.segment,
    COUNT(DISTINCT s.user_id) AS active_users,
    COUNT(*) AS total_sessions,
    ROUND(AVG(s.engagement_score), 2) AS avg_engagement_score,
    ROUND(AVG(s.session_minutes), 2) AS avg_session_minutes
FROM sessions s
JOIN users u ON u.user_id = s.user_id
GROUP BY u.segment
ORDER BY total_sessions DESC;

-- 4. Churn signal detection from trailing 30-day windows.
WITH activity AS (
    SELECT
        user_id,
        SUM(CASE WHEN session_start >= DATE '2026-03-16' THEN 1 ELSE 0 END) AS recent_logins,
        SUM(CASE WHEN session_start >= DATE '2026-02-14' AND session_start < DATE '2026-03-16' THEN 1 ELSE 0 END) AS prior_logins,
        AVG(CASE WHEN session_start >= DATE '2026-03-16' THEN engagement_score END) AS recent_engagement,
        AVG(CASE WHEN session_start >= DATE '2026-02-14' AND session_start < DATE '2026-03-16' THEN engagement_score END) AS prior_engagement
    FROM sessions
    GROUP BY user_id
)
SELECT
    u.user_id,
    u.user_name,
    u.segment,
    a.recent_logins,
    a.prior_logins,
    ROUND(COALESCE(a.prior_engagement, 0), 2) AS prior_engagement,
    ROUND(COALESCE(a.recent_engagement, 0), 2) AS recent_engagement,
    CASE
        WHEN a.prior_logins >= 4 AND a.recent_logins = 0 THEN 'high_risk'
        WHEN a.prior_logins > 0 AND a.recent_logins::NUMERIC / a.prior_logins < 0.5 THEN 'at_risk'
        ELSE 'stable'
    END AS churn_risk
FROM activity a
JOIN users u ON u.user_id = a.user_id
ORDER BY churn_risk DESC, recent_logins ASC, prior_logins DESC;

-- 5. Weekly recurring usage summary.
SELECT
    week_start,
    COUNT(*) AS sessions,
    COUNT(DISTINCT user_id) AS active_users,
    ROUND(AVG(session_minutes), 2) AS avg_session_minutes,
    ROUND(AVG(engagement_score), 2) AS avg_engagement_score
FROM sessions
GROUP BY week_start
ORDER BY week_start;

-- 6. Monthly recurring feature summary.
SELECT
    s.month_start,
    fe.feature_name,
    COUNT(*) AS feature_events,
    COUNT(DISTINCT fe.user_id) AS active_users
FROM feature_events fe
JOIN sessions s ON s.session_id = fe.session_id
GROUP BY s.month_start, fe.feature_name
ORDER BY s.month_start, feature_events DESC;
CREATE OR REPLACE TABLE analytics."search_booking_window_analysis" AS

        WITH base AS (
            SELECT
                TRY_CAST(srch_booking_window AS BIGINT) AS days,
                COALESCE(TRY_CAST(click_bool AS BIGINT), 0) AS click_flag,
                COALESCE(TRY_CAST(booking_bool AS BIGINT), 0) AS booking_flag
            FROM search.train
        )
        SELECT
            CASE
                WHEN days < 0 THEN 'Invalid'
                WHEN days <= 1 THEN '0-1 days'
                WHEN days <= 7 THEN '2-7 days'
                WHEN days <= 30 THEN '8-30 days'
                WHEN days <= 90 THEN '31-90 days'
                ELSE '91+ days'
            END AS booking_window_group,
            COUNT(*) AS impressions,
            ROUND(AVG(days), 2) AS avg_booking_window_days,
            SUM(click_flag) AS clicks,
            SUM(booking_flag) AS bookings,
            ROUND(100.0 * AVG(click_flag), 4) AS ctr_pct,
            ROUND(100.0 * AVG(booking_flag), 4)
                AS booking_per_impression_pct
        FROM base
        GROUP BY 1
        ORDER BY MIN(days)


CREATE OR REPLACE TABLE analytics."search_stay_duration_analysis" AS

        WITH base AS (
            SELECT
                TRY_CAST(srch_length_of_stay AS BIGINT) AS nights,
                COALESCE(TRY_CAST(click_bool AS BIGINT), 0) AS click_flag,
                COALESCE(TRY_CAST(booking_bool AS BIGINT), 0) AS booking_flag
            FROM search.train
        )
        SELECT
            CASE
                WHEN nights <= 0 THEN 'Invalid'
                WHEN nights = 1 THEN '1 night'
                WHEN nights BETWEEN 2 AND 3 THEN '2-3 nights'
                WHEN nights BETWEEN 4 AND 7 THEN '4-7 nights'
                WHEN nights BETWEEN 8 AND 14 THEN '8-14 nights'
                ELSE '15+ nights'
            END AS stay_duration_group,
            COUNT(*) AS impressions,
            SUM(click_flag) AS clicks,
            SUM(booking_flag) AS bookings,
            ROUND(100.0 * AVG(booking_flag), 4)
                AS booking_per_impression_pct
        FROM base
        GROUP BY 1
        ORDER BY MIN(nights)


CREATE OR REPLACE TABLE analytics."search_top_destinations" AS

        SELECT
            srch_destination_id,
            COUNT(*) AS impressions,
            COUNT(DISTINCT srch_id) AS distinct_searches,
            SUM(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)) AS clicks,
            SUM(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)) AS bookings,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)), 4) AS ctr_pct,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)), 4)
                AS booking_per_impression_pct
        FROM search.train
        WHERE srch_destination_id IS NOT NULL
        GROUP BY srch_destination_id
        ORDER BY bookings DESC, impressions DESC
        LIMIT 100


CREATE OR REPLACE TABLE analytics."search_property_country_analysis" AS

        SELECT
            prop_country_id,
            COUNT(*) AS impressions,
            SUM(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)) AS clicks,
            SUM(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)) AS bookings,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)), 4) AS ctr_pct,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)), 4)
                AS booking_per_impression_pct
        FROM search.train
        WHERE prop_country_id IS NOT NULL
        GROUP BY prop_country_id
        ORDER BY bookings DESC
        LIMIT 100


CREATE OR REPLACE TABLE analytics."recommendation_is_mobile_segmentation" AS

        SELECT
            COALESCE(CAST(is_mobile AS VARCHAR), 'Unknown')
                AS segment_value,
            COUNT(*) AS event_records,
            COUNT(DISTINCT user_id) AS distinct_users,
            SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                AS booking_event_share_pct
        FROM recommendations.train
        GROUP BY 1
        ORDER BY event_records DESC


CREATE OR REPLACE TABLE analytics."recommendation_is_package_segmentation" AS

        SELECT
            COALESCE(CAST(is_package AS VARCHAR), 'Unknown')
                AS segment_value,
            COUNT(*) AS event_records,
            COUNT(DISTINCT user_id) AS distinct_users,
            SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                AS booking_event_share_pct
        FROM recommendations.train
        GROUP BY 1
        ORDER BY event_records DESC


CREATE OR REPLACE TABLE analytics."recommendation_channel_segmentation" AS

        SELECT
            COALESCE(CAST(channel AS VARCHAR), 'Unknown')
                AS segment_value,
            COUNT(*) AS event_records,
            COUNT(DISTINCT user_id) AS distinct_users,
            SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                AS booking_event_share_pct
        FROM recommendations.train
        GROUP BY 1
        ORDER BY event_records DESC


CREATE OR REPLACE TABLE analytics."recommendation_destination_type_analysis" AS

        SELECT
            srch_destination_type_id,
            COUNT(*) AS event_records,
            COUNT(DISTINCT user_id) AS distinct_users,
            SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                AS booking_event_share_pct
        FROM recommendations.train
        WHERE srch_destination_type_id IS NOT NULL
        GROUP BY 1
        ORDER BY event_records DESC


CREATE OR REPLACE TABLE analytics."recommendation_checkin_lead_time" AS

        WITH base AS (
            SELECT
                DATE_DIFF(
                    'day',
                    CAST(date_time AS DATE),
                    srch_ci
                ) AS lead_days,
                COALESCE(TRY_CAST(is_booking AS BIGINT), 0) AS booking_flag
            FROM recommendations.train
            WHERE date_time IS NOT NULL
              AND srch_ci IS NOT NULL
        )
        SELECT
            CASE
                WHEN lead_days < 0 THEN 'Invalid'
                WHEN lead_days <= 1 THEN '0-1 days'
                WHEN lead_days <= 7 THEN '2-7 days'
                WHEN lead_days <= 30 THEN '8-30 days'
                WHEN lead_days <= 90 THEN '31-90 days'
                ELSE '91+ days'
            END AS lead_time_group,
            COUNT(*) AS event_records,
            SUM(booking_flag) AS booking_events,
            ROUND(100.0 * AVG(booking_flag), 4)
                AS booking_event_share_pct,
            ROUND(AVG(lead_days), 2) AS avg_lead_days
        FROM base
        GROUP BY 1
        ORDER BY MIN(lead_days)


CREATE OR REPLACE TABLE analytics."recommendation_stay_duration_analysis" AS

        WITH base AS (
            SELECT
                DATE_DIFF('day', srch_ci, srch_co) AS stay_nights,
                COALESCE(TRY_CAST(is_booking AS BIGINT), 0) AS booking_flag
            FROM recommendations.train
            WHERE srch_ci IS NOT NULL
              AND srch_co IS NOT NULL
        )
        SELECT
            CASE
                WHEN stay_nights <= 0 THEN 'Invalid'
                WHEN stay_nights = 1 THEN '1 night'
                WHEN stay_nights BETWEEN 2 AND 3 THEN '2-3 nights'
                WHEN stay_nights BETWEEN 4 AND 7 THEN '4-7 nights'
                WHEN stay_nights BETWEEN 8 AND 14 THEN '8-14 nights'
                ELSE '15+ nights'
            END AS stay_duration_group,
            COUNT(*) AS event_records,
            SUM(booking_flag) AS booking_events,
            ROUND(100.0 * AVG(booking_flag), 4)
                AS booking_event_share_pct,
            ROUND(AVG(stay_nights), 2) AS avg_stay_nights
        FROM base
        GROUP BY 1
        ORDER BY MIN(stay_nights)

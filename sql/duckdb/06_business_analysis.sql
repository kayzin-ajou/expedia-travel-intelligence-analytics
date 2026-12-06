CREATE OR REPLACE TABLE analytics."search_kpis" AS

        WITH base AS (
            SELECT
                srch_id,
                COALESCE(TRY_CAST(click_bool AS BIGINT), 0) AS click_flag,
                COALESCE(TRY_CAST(booking_bool AS BIGINT), 0) AS booking_flag
                , TRY_CAST(gross_bookings_usd AS DOUBLE) AS gross_bookings_usd
            FROM search.train
        )
        SELECT
            COUNT(DISTINCT srch_id) AS total_searches,
            COUNT(*) AS total_impressions,
            SUM(click_flag) AS clicked_impressions,
            SUM(booking_flag) AS booked_impressions,
            COUNT(DISTINCT CASE WHEN click_flag = 1 THEN srch_id END)
                AS searches_with_click,
            COUNT(DISTINCT CASE WHEN booking_flag = 1 THEN srch_id END)
                AS searches_with_booking,
            ROUND(100.0 * SUM(click_flag) / NULLIF(COUNT(*), 0), 4)
                AS impression_ctr_pct,
            ROUND(100.0 * SUM(booking_flag) / NULLIF(COUNT(*), 0), 4)
                AS booking_per_impression_pct,
            ROUND(
                100.0 * COUNT(DISTINCT CASE WHEN booking_flag = 1 THEN srch_id END)
                / NULLIF(COUNT(DISTINCT srch_id), 0), 4
            ) AS search_booking_rate_pct,
            SUM(CASE WHEN booking_flag = 1 THEN COALESCE(TRY_CAST(gross_bookings_usd AS DOUBLE), 0) ELSE 0 END) AS gross_booking_value
        FROM base
    ;

CREATE OR REPLACE TABLE analytics."search_session_summary" AS

        WITH base AS (
            SELECT
                srch_id,
                COALESCE(TRY_CAST(click_bool AS BIGINT), 0) AS click_flag,
                COALESCE(TRY_CAST(booking_bool AS BIGINT), 0) AS booking_flag
                , TRY_CAST(gross_bookings_usd AS DOUBLE) AS gross_bookings_usd
            FROM search.train
        )
        SELECT
            srch_id,
            COUNT(*) AS impressions,
            SUM(click_flag) AS clicks,
            SUM(booking_flag) AS bookings,
            MAX(click_flag) AS has_click,
            MAX(booking_flag) AS has_booking
            , SUM(CASE WHEN booking_flag = 1 THEN COALESCE(gross_bookings_usd, 0) ELSE 0 END) AS gross_booking_value
        FROM base
        GROUP BY srch_id
    ;

CREATE OR REPLACE TABLE analytics."search_position_performance" AS

            SELECT
                TRY_CAST(position AS BIGINT) AS search_position,
                COUNT(*) AS impressions,
                SUM(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)) AS clicks,
                SUM(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)) AS bookings,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)), 4) AS ctr_pct,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)), 4) AS booking_rate_pct
            FROM search.train
            WHERE TRY_CAST(position AS BIGINT) IS NOT NULL
            GROUP BY 1
            ORDER BY 1
        ;

CREATE OR REPLACE TABLE analytics."search_price_deciles" AS

            WITH priced AS (
                SELECT
                    TRY_CAST(price_usd AS DOUBLE) AS price,
                    COALESCE(TRY_CAST(click_bool AS BIGINT), 0) AS click_flag,
                    COALESCE(TRY_CAST(booking_bool AS BIGINT), 0) AS booking_flag,
                    NTILE(10) OVER (
                        ORDER BY TRY_CAST(price_usd AS DOUBLE)
                    ) AS price_decile
                FROM search.train
                WHERE TRY_CAST(price_usd AS DOUBLE) IS NOT NULL
            )
            SELECT
                price_decile,
                COUNT(*) AS impressions,
                ROUND(MIN(price), 2) AS min_price,
                ROUND(MAX(price), 2) AS max_price,
                ROUND(AVG(price), 2) AS avg_price,
                ROUND(100.0 * AVG(click_flag), 4) AS ctr_pct,
                ROUND(100.0 * AVG(booking_flag), 4) AS booking_rate_pct
            FROM priced
            GROUP BY price_decile
            ORDER BY price_decile
        ;

CREATE OR REPLACE TABLE analytics."search_hotel_rating_performance" AS

            SELECT
                prop_starrating,
                COUNT(*) AS impressions,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)), 4) AS ctr_pct,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)), 4) AS booking_rate_pct
            FROM search.train
            WHERE prop_starrating IS NOT NULL
            GROUP BY prop_starrating
            ORDER BY prop_starrating
        ;

CREATE OR REPLACE TABLE analytics."search_promotion_performance" AS

            SELECT
                promotion_flag,
                COUNT(*) AS impressions,
                SUM(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)) AS clicks,
                SUM(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)) AS bookings,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(click_bool AS BIGINT), 0)), 4) AS ctr_pct,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)), 4) AS booking_rate_pct
            FROM search.train
            GROUP BY promotion_flag
            ORDER BY promotion_flag
        ;

CREATE OR REPLACE TABLE analytics."recommendation_kpis" AS

    SELECT
        COUNT(*) AS event_records,
        NULL AS distinct_searches,
        COUNT(DISTINCT user_id) AS distinct_users,
        SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
        COUNT(*) - SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS non_booking_events,
        ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
            AS booking_event_share_pct
    FROM recommendations.train
;

CREATE OR REPLACE TABLE analytics."recommendation_cluster_performance" AS

        SELECT
            hotel_cluster,
            COUNT(*) AS event_records,
            SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                AS booking_event_share_pct
            , COUNT(DISTINCT user_id) AS distinct_users
        FROM recommendations.train
        GROUP BY hotel_cluster
        ORDER BY booking_events DESC, event_records DESC
    ;

CREATE OR REPLACE TABLE analytics."recommendation_destination_performance" AS

        SELECT
            srch_destination_id,
            COUNT(*) AS event_records,
            SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                AS booking_event_share_pct
            , COUNT(DISTINCT user_id) AS distinct_users
        FROM recommendations.train
        WHERE srch_destination_id IS NOT NULL
        GROUP BY srch_destination_id
        ORDER BY event_records DESC
    ;

CREATE OR REPLACE TABLE analytics."recommendation_monthly_performance" AS

        SELECT
            DATE_TRUNC(
                'month', TRY_CAST(date_time AS TIMESTAMP)
            ) AS activity_month,
            COUNT(*) AS event_records,
            SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
            ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                AS booking_event_share_pct
        FROM recommendations.train
        WHERE TRY_CAST(date_time AS TIMESTAMP) IS NOT NULL
        GROUP BY 1
        ORDER BY 1
    ;

CREATE OR REPLACE TABLE analytics."recommendation_is_mobile_performance" AS

            SELECT
                "is_mobile" AS segment_value,
                COUNT(*) AS event_records,
                SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                    AS booking_event_share_pct
            FROM recommendations.train
            GROUP BY "is_mobile"
            ORDER BY event_records DESC
        ;

CREATE OR REPLACE TABLE analytics."recommendation_is_package_performance" AS

            SELECT
                "is_package" AS segment_value,
                COUNT(*) AS event_records,
                SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                    AS booking_event_share_pct
            FROM recommendations.train
            GROUP BY "is_package"
            ORDER BY event_records DESC
        ;

CREATE OR REPLACE TABLE analytics."recommendation_channel_performance" AS

            SELECT
                "channel" AS segment_value,
                COUNT(*) AS event_records,
                SUM(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)) AS booking_events,
                ROUND(100.0 * AVG(COALESCE(TRY_CAST(is_booking AS BIGINT), 0)), 4)
                    AS booking_event_share_pct
            FROM recommendations.train
            GROUP BY "channel"
            ORDER BY event_records DESC
        ;

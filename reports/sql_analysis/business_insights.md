# Expedia Business Analytics — SQL Findings

## 1. Executive Overview

This report summarizes measured results from the Expedia SQL analysis.
All findings are descriptive and do not establish causal relationships.

## 2. Personalized Hotel Search

### Search & Booking KPIs

- **total_searches:** 399,344
- **total_impressions:** 9,917,530
- **clicked_impressions:** 443,672
- **booked_impressions:** 276,593
- **searches_with_click:** 399,344
- **searches_with_booking:** 276,593
- **impression_ctr_pct:** 4.4736
- **booking_per_impression_pct:** 2.7889
- **search_booking_rate_pct:** 69.2618
- **gross_booking_value:** 106,911,133.0800

### Search Ranking Performance

| search_position | impressions | clicks | bookings | ctr_pct | booking_rate_pct |
| --- | --- | --- | --- | --- | --- |
| 1 | 398,569 | 76,998 | 56,353 | 19.3186 | 14.1388 |
| 2 | 398,466 | 53,734 | 37,723 | 13.4852 | 9.4671 |
| 3 | 398,484 | 42,050 | 28,567 | 10.5525 | 7.1689 |
| 4 | 386,427 | 33,914 | 22,259 | 8.7763 | 5.7602 |
| 5 | 18,600 | 429 | 213 | 2.3065 | 1.1452 |
| 6 | 398,100 | 28,283 | 17,921 | 7.1045 | 4.5016 |
| 7 | 389,223 | 23,461 | 14,542 | 6.0276 | 3.7362 |
| 8 | 380,362 | 20,020 | 12,197 | 5.2634 | 3.2067 |
| 9 | 372,011 | 17,283 | 10,168 | 4.6458 | 2.7333 |
| 10 | 346,767 | 15,123 | 8,871 | 4.3611 | 2.5582 |

### Price Decile Analysis

| price_decile | impressions | min_price | max_price | avg_price | ctr_pct | booking_rate_pct |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 991,753 | 0.0000 | 61.0000 | 48.6800 | 4.3727 | 2.8120 |
| 2 | 991,753 | 61.0000 | 78.9000 | 70.0300 | 4.6362 | 3.1330 |
| 3 | 991,753 | 78.9000 | 92.1100 | 85.2400 | 4.9418 | 3.3618 |
| 4 | 991,753 | 92.1100 | 107.0000 | 99.5000 | 4.9811 | 3.2810 |
| 5 | 991,753 | 107.0000 | 122.0700 | 114.4400 | 4.8837 | 3.1877 |
| 6 | 991,753 | 122.0700 | 142.0000 | 131.9900 | 4.8317 | 3.0754 |
| 7 | 991,753 | 142.0000 | 169.0000 | 154.3800 | 4.6144 | 2.8042 |
| 8 | 991,753 | 169.0000 | 205.0000 | 185.1300 | 4.3518 | 2.5602 |
| 9 | 991,753 | 205.0000 | 277.0900 | 236.2600 | 4.0499 | 2.2621 |
| 10 | 991,753 | 277.0900 | 19,726,328.0000 | 1,292.1800 | 3.0729 | 1.4119 |

### Hotel Rating Performance

| prop_starrating | impressions | ctr_pct | booking_rate_pct |
| --- | --- | --- | --- |
| 0 | 337,794 | 2.8988 | 1.6525 |
| 1 | 34,514 | 2.7960 | 1.2719 |
| 2 | 1,788,994 | 3.3872 | 2.1740 |
| 3 | 3,897,419 | 4.3842 | 2.7980 |
| 4 | 3,045,848 | 5.3883 | 3.3387 |
| 5 | 812,961 | 4.5921 | 2.5758 |

### Promotion Performance

| promotion_flag | impressions | clicks | bookings | ctr_pct | booking_rate_pct |
| --- | --- | --- | --- | --- | --- |
| 0 | 7,777,708 | 314,417 | 192,672 | 4.0425 | 2.4772 |
| 1 | 2,139,822 | 129,255 | 83,921 | 6.0405 | 3.9219 |

### Search Device Segmentation

Analysis table not available.

### Search Package Segmentation

Analysis table not available.

### Booking Window Analysis

| booking_window_group | impressions | avg_booking_window_days | clicks | bookings | ctr_pct | booking_per_impression_pct |
| --- | --- | --- | --- | --- | --- | --- |
| 0-1 days | 1,300,661 | 0.5700 | 57,457 | 43,667 | 4.4175 | 3.3573 |
| 2-7 days | 2,088,839 | 4.1100 | 93,331 | 65,073 | 4.4681 | 3.1153 |
| 8-30 days | 2,950,085 | 17.0600 | 131,739 | 82,929 | 4.4656 | 2.8111 |
| 31-90 days | 2,345,949 | 53.5100 | 105,136 | 58,437 | 4.4816 | 2.4910 |
| 91+ days | 1,231,996 | 152.5400 | 56,009 | 26,487 | 4.5462 | 2.1499 |

### Length of Stay Analysis

| stay_duration_group | impressions | clicks | bookings | booking_per_impression_pct |
| --- | --- | --- | --- | --- |
| 1 night | 4,289,202 | 189,218 | 135,857 | 3.1674 |
| 2-3 nights | 3,829,154 | 172,348 | 103,628 | 2.7063 |
| 4-7 nights | 1,570,782 | 71,445 | 33,414 | 2.1272 |
| 8-14 nights | 202,395 | 9,418 | 3,287 | 1.6241 |
| 15+ nights | 25,997 | 1,243 | 407 | 1.5656 |

### Top Search Destinations

| srch_destination_id | impressions | distinct_searches | clicks | bookings | ctr_pct | booking_per_impression_pct |
| --- | --- | --- | --- | --- | --- | --- |
| 8,192 | 140,182 | 4,925 | 5,620 | 3,105 | 4.0091 | 2.2150 |
| 4,562 | 114,350 | 4,089 | 4,641 | 2,537 | 4.0586 | 2.2186 |
| 9,402 | 82,842 | 2,808 | 3,160 | 2,009 | 3.8145 | 2.4251 |
| 10,979 | 69,369 | 2,596 | 2,893 | 1,616 | 4.1705 | 2.3296 |
| 13,292 | 63,602 | 2,319 | 2,666 | 1,371 | 4.1917 | 2.1556 |
| 18,774 | 53,072 | 1,809 | 2,054 | 1,364 | 3.8702 | 2.5701 |
| 8,347 | 64,198 | 2,324 | 2,671 | 1,363 | 4.1606 | 2.1231 |
| 13,870 | 60,151 | 1,969 | 2,181 | 1,325 | 3.6259 | 2.2028 |
| 23,904 | 52,679 | 1,849 | 2,047 | 1,234 | 3.8858 | 2.3425 |
| 13,216 | 48,447 | 1,666 | 1,857 | 1,150 | 3.8331 | 2.3737 |

## 3. Hotel Recommendation Analytics

### Recommendation Dataset KPIs

- **event_records:** 37,670,293
- **distinct_searches:** N/A
- **distinct_users:** 1,198,786
- **booking_events:** 3,000,693
- **non_booking_events:** 34,669,600
- **booking_event_share_pct:** 7.9657

### Hotel Cluster Performance — Top 10

| hotel_cluster | event_records | booking_events | booking_event_share_pct | distinct_users |
| --- | --- | --- | --- | --- |
| 91 | 1,043,720 | 120,972 | 11.5905 | 319,400 |
| 48 | 754,033 | 85,377 | 11.3227 | 280,005 |
| 42 | 551,605 | 73,123 | 13.2564 | 217,073 |
| 59 | 570,291 | 66,609 | 11.6798 | 229,530 |
| 28 | 507,016 | 63,978 | 12.6185 | 214,926 |
| 16 | 477,868 | 56,676 | 11.8602 | 209,698 |
| 18 | 545,284 | 55,659 | 10.2073 | 227,751 |
| 95 | 509,266 | 55,125 | 10.8244 | 203,888 |
| 50 | 489,892 | 54,409 | 11.1063 | 203,422 |
| 82 | 503,755 | 54,320 | 10.7830 | 165,761 |

### Destination Performance — Top 10

| srch_destination_id | event_records | booking_events | booking_event_share_pct | distinct_users |
| --- | --- | --- | --- | --- |
| 8,250 | 1,333,657 | 97,678 | 7.3241 | 191,524 |
| 8,267 | 1,005,794 | 57,680 | 5.7348 | 137,444 |
| 8,791 | 619,520 | 18,342 | 2.9607 | 82,416 |
| 8,268 | 529,007 | 23,168 | 4.3795 | 73,498 |
| 8,253 | 498,195 | 28,297 | 5.6799 | 68,480 |
| 8,745 | 495,947 | 25,713 | 5.1846 | 69,448 |
| 8,279 | 417,382 | 30,320 | 7.2643 | 72,449 |
| 11,439 | 367,301 | 9,397 | 2.5584 | 51,740 |
| 8,260 | 344,878 | 18,273 | 5.2984 | 59,054 |
| 12,206 | 338,597 | 23,258 | 6.8689 | 63,514 |

### Monthly Recommendation Events

| activity_month | event_records | booking_events | booking_event_share_pct |
| --- | --- | --- | --- |
| 2013-01-01 00:00:00 | 771,174 | 68,894 | 8.9337 |
| 2013-02-01 00:00:00 | 818,230 | 77,384 | 9.4575 |
| 2013-03-01 00:00:00 | 1,000,930 | 89,031 | 8.8948 |
| 2013-04-01 00:00:00 | 942,501 | 85,899 | 9.1139 |
| 2013-05-01 00:00:00 | 961,762 | 90,942 | 9.4558 |
| 2013-06-01 00:00:00 | 1,008,809 | 90,610 | 8.9819 |
| 2013-07-01 00:00:00 | 1,096,199 | 95,810 | 8.7402 |
| 2013-08-01 00:00:00 | 1,024,655 | 94,400 | 9.2129 |
| 2013-09-01 00:00:00 | 958,569 | 89,230 | 9.3087 |
| 2013-10-01 00:00:00 | 971,716 | 91,181 | 9.3835 |
| 2013-11-01 00:00:00 | 813,072 | 76,718 | 9.4356 |
| 2013-12-01 00:00:00 | 819,264 | 74,290 | 9.0679 |
| 2014-01-01 00:00:00 | 1,182,191 | 100,711 | 8.5190 |
| 2014-02-01 00:00:00 | 1,157,142 | 98,292 | 8.4944 |
| 2014-03-01 00:00:00 | 1,742,243 | 137,341 | 7.8830 |
| 2014-04-01 00:00:00 | 1,769,826 | 144,177 | 8.1464 |
| 2014-05-01 00:00:00 | 1,878,546 | 153,949 | 8.1951 |
| 2014-06-01 00:00:00 | 2,182,035 | 165,345 | 7.5776 |
| 2014-07-01 00:00:00 | 2,797,368 | 194,550 | 6.9548 |
| 2014-08-01 00:00:00 | 2,749,075 | 196,055 | 7.1317 |
| 2014-09-01 00:00:00 | 2,742,098 | 197,771 | 7.2124 |
| 2014-10-01 00:00:00 | 2,733,919 | 202,426 | 7.4042 |
| 2014-11-01 00:00:00 | 2,621,651 | 188,578 | 7.1931 |
| 2014-12-01 00:00:00 | 2,927,318 | 197,109 | 6.7334 |

### Mobile Segmentation

| segment_value | event_records | distinct_users | booking_events | booking_event_share_pct |
| --- | --- | --- | --- | --- |
| 0 | 32,587,572 | 1,114,575 | 2,702,986 | 8.2945 |
| 1 | 5,082,721 | 370,041 | 297,707 | 5.8572 |

### Package Segmentation

| segment_value | event_records | distinct_users | booking_events | booking_event_share_pct |
| --- | --- | --- | --- | --- |
| 0 | 28,293,998 | 1,096,840 | 2,590,505 | 9.1557 |
| 1 | 9,376,295 | 746,269 | 410,188 | 4.3747 |

### Channel Segmentation

| segment_value | event_records | distinct_users | booking_events | booking_event_share_pct |
| --- | --- | --- | --- | --- |
| 9 | 20,881,299 | 940,675 | 1,768,785 | 8.4707 |
| 0 | 4,685,201 | 479,663 | 341,358 | 7.2859 |
| 1 | 3,819,309 | 406,640 | 262,254 | 6.8665 |
| 2 | 2,966,352 | 385,985 | 179,186 | 6.0406 |
| 5 | 2,326,077 | 73,217 | 218,624 | 9.3988 |
| 3 | 1,676,536 | 235,678 | 94,925 | 5.6620 |
| 4 | 823,023 | 92,721 | 110,461 | 13.4214 |
| 7 | 313,195 | 64,563 | 12,463 | 3.9793 |
| 8 | 112,265 | 15,842 | 9,315 | 8.2973 |
| 6 | 60,833 | 11,281 | 2,886 | 4.7441 |
| 10 | 6,203 | 1,313 | 436 | 7.0289 |

## 4. Evidence-Based Business Findings

The following observations are generated from the measured aggregates.

- **Search ranking:** Highest observed booking rate: 14.1388 (search_position=1, impressions=398,569, clicks=76,998, bookings=56,353, ctr_pct=19.3186)

- **Price segmentation:** Highest observed booking rate: 3.3618 (price_decile=3, impressions=991,753, min_price=78.9000, max_price=92.1100, avg_price=85.2400, ctr_pct=4.9418)

- **Hotel ratings:** Highest observed booking rate: 3.3387 (prop_starrating=4, impressions=3,045,848, ctr_pct=5.3883)

- **Hotel recommendation:** Highest observed booking-event share: 14.4316 (hotel_cluster=32, event_records=290,252, booking_events=41,888, distinct_users=130,543)

## 5. Business Recommendations

Recommendations should be developed after reviewing the measured segment differences.

1. **Search relevance:** Investigate positions with stronger booking performance and validate ranking quality.
2. **Pricing:** Review price segments with different booking rates while controlling for hotel and market mix.
3. **Customer experience:** Compare mobile, package and channel segments before prioritizing UX changes.
4. **Recommendation strategy:** Evaluate popular hotel clusters and recommendation coverage using a separate ranking model.
5. **Destination strategy:** Investigate high-volume destinations and differences in booking-event share.

These are investigation priorities, not proven causal interventions.

## 6. Analytical Limitations

- Dataset A and Dataset B originate from separate competitions and are not directly joined.
- Dataset A search-result observations are not equivalent to all Expedia website visits.
- Impression-level booking rate and search-level booking conversion rate use different denominators.
- Dataset B booking-event share is not a customer conversion rate.
- Hotel cluster IDs are categorical identifiers, not hotel names.
- Observational differences do not prove that price, rank or promotion caused a booking.
- Historical data may not represent current travel-market behavior.

## 7. Reproducibility

- DuckDB: `database/expedia_analytics.duckdb`
- SQL source: `sql/duckdb/06_business_analysis.sql`
- Advanced SQL: `sql/duckdb/07_advanced_segmentation.sql`
- Results: `reports/sql_analysis/`

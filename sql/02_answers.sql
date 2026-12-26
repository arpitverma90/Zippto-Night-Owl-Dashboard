-- Q01 | Delivered orders across all 16 weeks
SELECT count(*) AS delivered_orders FROM delivered;
-- Q02 | Net GMV by city since launch, ranked
SELECT rank() OVER (ORDER BY sum(net_gmv) DESC) AS pos,
       city, sum(net_gmv) AS net_gmv_inr
FROM post GROUP BY city ORDER BY pos;
-- Q03 | Night share of post-launch orders (%)
SELECT round(100.0*count(*) FILTER (WHERE band='Night')
             /count(*),4) AS night_pct FROM post;
-- Q04 | Gross AOV since launch (INR)
SELECT band,round(avg(gmv),2) AS aov
FROM post GROUP BY band ORDER BY band DESC;
-- Q05 | On-time deliveries since launch (%)
SELECT band,round(100*avg(on_time),4) AS on_time_pct
FROM post GROUP BY band ORDER BY band DESC;
-- Q06 | Contribution per order since launch (INR)
SELECT band,round(sum(cm)/sum(units),2) AS cm_per_order
FROM ledger GROUP BY band ORDER BY band DESC;
-- Q07 | Lowest contribution per night order (INR)
SELECT city,round(sum(cm)/sum(units),2) AS cm_per_order
FROM ledger WHERE band='Night' GROUP BY city
ORDER BY sum(cm)/sum(units) LIMIT 1;
-- Q08 | Night buyers who ordered at least twice (%)
SELECT round(100.0*count(*) FILTER (WHERE n>=2)
             /count(*),4) AS repeat_pct
FROM night_users WHERE n>0;
-- Q09 | Refunded GMV as a share of gross GMV (%)
SELECT band,round(100*sum(refund)/sum(gmv),4) AS refund_pct
FROM post GROUP BY band ORDER BY band DESC;
-- Q10 | Duplicate rows removed across all statuses
SELECT count(*)-count(DISTINCT order_id) AS duplicates
FROM raw_orders;
-- Q11 | UTC timestamps in the untouched file
SELECT count(*) AS utc_rows FROM raw_orders
WHERE ends_with(created_at,'Z');
-- Q12 | Night orders per assigned user and relative lift
WITH rates AS (
 SELECT avg(n) FILTER (WHERE arm='free_delivery') AS f,
        avg(n) FILTER (WHERE arm='control') AS c
 FROM night_users
)
SELECT round(f,6) AS free_delivery,round(c,6) AS control,
       round(100*(f/c-1),4) AS lift_pct FROM rates;

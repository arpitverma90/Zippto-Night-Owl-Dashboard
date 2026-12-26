-- DuckDB. Run from the repository root, after extracting v1.1 into data/.
SET TimeZone = 'Asia/Kolkata';
CREATE OR REPLACE TABLE raw_orders AS
SELECT * FROM read_csv('data/orders.csv', types={'created_at':'VARCHAR','gmv':'DECIMAL(12,2)',
 'discount':'DECIMAL(12,2)','delivery_fee':'DECIMAL(12,2)'}, nullstr='');
CREATE OR REPLACE TABLE stores AS FROM read_csv('data/stores.csv');
CREATE OR REPLACE TABLE customers AS FROM read_csv('data/customers.csv');
CREATE OR REPLACE TABLE riders AS FROM read_csv('data/riders.csv');
CREATE OR REPLACE TABLE assignments AS FROM read_csv('data/experiment_assignment.csv');
CREATE OR REPLACE TABLE rates AS FROM read_csv('data/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE policy AS
SELECT gross_margin_on_goods::DECIMAL(5,4) AS take_rate, packaging_cost_per_order AS pack,
 night_store_cost_per_store_per_night_inr AS fixed_cost
FROM read_json_auto('data/cost_sheet.json');
CREATE OR REPLACE TABLE normalized AS
SELECT o.* EXCLUDE(city), o.city AS original_city, s.city, s.night_enabled,
 ends_with(created_at,'Z') AS utc_flag,
 replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP AS wall_time,
 wall_time + IF(utc_flag, INTERVAL '330 minutes', INTERVAL '0 minutes') AS ist
FROM raw_orders o LEFT JOIN stores s USING(store_id);

-- Validate agreement across repeated IDs before keeping one canonical event.
CREATE OR REPLACE TABLE conflicts AS
SELECT order_id FROM (
 SELECT DISTINCT * EXCLUDE(original_city, created_at, source_system, wall_time, utc_flag) FROM normalized
) GROUP BY order_id HAVING count(*)>1;
SELECT IF(count(*)=0, 'ok', error('ID conflict after normalization')) FROM conflicts;
CREATE OR REPLACE TABLE events AS
SELECT * FROM normalized
QUALIFY row_number() OVER(PARTITION BY order_id ORDER BY utc_flag,original_city)=1;
CREATE OR REPLACE VIEW real_events AS SELECT * FROM events WHERE NOT is_test;
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
FROM real_events WHERE status='REFUNDED' GROUP BY 1;
CREATE OR REPLACE TABLE delivered AS
SELECT e.order_id,e.customer_id,e.store_id,e.city,e.rider_id,e.ist,e.ist::DATE AS dt,
 hour(e.ist) AS hr, IF(hour(e.ist)<4,'Night','Day') AS band,
 e.ist >= TIMESTAMP '2026-09-28 00:00:00' AS launched,
 1+floor((e.ist::DATE - DATE '2026-09-28')/7)::INTEGER AS wk,
 a.experiment_group AS arm, e.gmv,e.discount,e.delivery_fee,e.promo_code,
 coalesce(r.refund,0) AS refund, e.gmv-coalesce(r.refund,0) AS net_gmv,
 e.promised_minutes, e.delivered_minutes, (e.delivered_minutes<=e.promised_minutes)::INT AS on_time,
 p.take_rate*(e.gmv-e.discount)+e.delivery_fee AS revenue,
 h.rider_cost_per_order AS rider, p.pack AS packaging,
 revenue - rider - packaging AS variable_cm
FROM real_events e LEFT JOIN refunds r USING(order_id)
LEFT JOIN assignments a USING(customer_id)
LEFT JOIN rates h ON h.hour=hour(e.ist) CROSS JOIN policy p
WHERE e.status='DELIVERED';
CREATE OR REPLACE VIEW post AS SELECT * FROM delivered WHERE launched;
-- All 56 service dates are fixed by the brief, independently of order activity.
CREATE OR REPLACE TABLE store_nights AS
WITH calendar AS (
 SELECT store_id,city,d::DATE AS dt, fixed_cost
 FROM stores CROSS JOIN policy CROSS JOIN
 generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL '1 day') AS t(d)
 WHERE night_enabled
), counts AS (
 SELECT store_id,dt,count(*) AS n FROM post WHERE band='Night' GROUP BY 1,2
)
SELECT calendar.*,coalesce(n,0) AS n FROM calendar LEFT JOIN counts USING(store_id,dt);

-- The ledger has one row per delivered order, plus cost-only entries for empty nights.
-- Never count the latter as orders. An empty night has no buyer or experimental arm.
CREATE OR REPLACE TABLE ledger AS
WITH booked AS (
 SELECT p.*,coalesce(s.fixed_cost/nullif(s.n,0),0) AS store_cost,1 AS units
 FROM post p LEFT JOIN store_nights s ON p.dt=s.dt AND p.store_id=s.store_id AND p.band='Night'
), combined AS (
 SELECT * FROM booked
 UNION ALL BY NAME
 SELECT city,store_id,dt,1+floor((dt-DATE '2026-09-28')/7)::INT AS wk,
 'Night' AS band, fixed_cost AS store_cost, 0 AS units,0 AS variable_cm
 FROM store_nights WHERE n=0
)
SELECT *,variable_cm-store_cost AS cm FROM combined;
CREATE OR REPLACE VIEW night_users AS
SELECT a.customer_id,a.experiment_group AS arm,count(p.order_id) AS n
FROM assignments a LEFT JOIN post p ON a.customer_id=p.customer_id AND p.band='Night'
GROUP BY 1,2;

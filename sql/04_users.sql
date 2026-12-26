-- A row per randomised customer, including zero purchasers in every outcome.
WITH p AS (
 SELECT customer_id,
 count(*) FILTER (WHERE NOT launched) AS pre_orders,
 sum(gmv) FILTER (WHERE NOT launched) AS pre_gmv
 FROM delivered GROUP BY 1
), x AS (
 SELECT customer_id,
 count(*) FILTER (WHERE band='Night') AS n,
 count(*) FILTER (WHERE band='Day') AS d,
 sum(gmv) FILTER (WHERE band='Night') AS ng,
 sum(variable_cm) FILTER (WHERE band='Night') AS vc,
 sum(cm) FILTER (WHERE band='Night') AS nc,
 sum(cm) FILTER (WHERE band='Day') AS dc,
 count(DISTINCT wk) FILTER (WHERE band='Night') AS weeks_active,
 count(*) FILTER (WHERE band='Night' AND wk=1) AS w1,
 count(*) FILTER (WHERE band='Night' AND wk=2) AS w2,
 count(*) FILTER (WHERE band='Night' AND wk=3) AS w3,
 count(*) FILTER (WHERE band='Night' AND wk=4) AS w4,
 count(*) FILTER (WHERE band='Night' AND wk=5) AS w5,
 count(*) FILTER (WHERE band='Night' AND wk=6) AS w6,
 count(*) FILTER (WHERE band='Night' AND wk=7) AS w7,
 count(*) FILTER (WHERE band='Night' AND wk=8) AS w8
 FROM ledger WHERE units=1 GROUP BY 1
)
SELECT a.customer_id, a.experiment_group AS arm, c.city,
 DATE '2026-09-28'-c.signup_date AS tenure_days,
 coalesce(p.pre_orders,0) AS pre_orders, coalesce(p.pre_gmv,0) AS pre_gmv,
 coalesce(x.n,0) AS n, coalesce(x.d,0) AS d, coalesce(x.ng,0) AS ng,
 coalesce(x.vc,0) AS vc, coalesce(x.nc,0) AS nc, coalesce(x.dc,0) AS dc,
 coalesce(x.weeks_active,0) AS weeks_active,
 coalesce(w1,0) AS w1,coalesce(w2,0) AS w2,coalesce(w3,0) AS w3,coalesce(w4,0) AS w4,
 coalesce(w5,0) AS w5,coalesce(w6,0) AS w6,coalesce(w7,0) AS w7,coalesce(w8,0) AS w8
FROM assignments a JOIN customers c USING(customer_id)
LEFT JOIN x USING(customer_id) LEFT JOIN p USING(customer_id) ORDER BY 1;

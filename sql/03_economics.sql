-- Columns through cm are totals. Hourly rows use the same store-night allocations.
SELECT city,band,hr,sum(units) AS orders,sum(gmv) AS gmv,sum(refund) AS refund,
 sum(net_gmv) AS net_gmv,sum(discount) AS discount,sum(delivery_fee) AS fees,
 sum(revenue) AS revenue,sum(rider) AS rider,sum(packaging) AS packaging,
 sum(variable_cm) AS pre_store_cm,sum(store_cost) AS store_cost,sum(cm) AS cm,
 sum(cm)/nullif(sum(units),0) AS cm_per_order,
 sum(cm-refund*(SELECT take_rate FROM policy))/nullif(sum(units),0) AS cm_refund_scenario,
 avg(gmv) AS aov,100*avg(on_time) AS on_time_pct,100*sum(refund)/sum(gmv) AS refund_pct,
 count(DISTINCT customer_id) AS buyers
FROM ledger GROUP BY GROUPING SETS
 ((city,band,hr),(city,band),(band,hr),(band),(city),())
ORDER BY city NULLS FIRST,band NULLS FIRST,hr NULLS FIRST;

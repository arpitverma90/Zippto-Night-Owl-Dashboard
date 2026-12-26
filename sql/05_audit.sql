-- Each row is a diagnostic. Overlapping flags are not successive exclusions.
SELECT '01 raw events' AS test,count(*) AS affected FROM raw_orders
UNION ALL SELECT '02 raw UTC',count(*) FROM normalized WHERE utc_flag
UNION ALL SELECT '03 UTC source disagreement',count(*) FROM normalized WHERE (source_system='legacy_pos')<>utc_flag
UNION ALL SELECT '04 date moves',count(*) FROM normalized WHERE wall_time::DATE<>ist::DATE
UNION ALL SELECT '05 band moves',count(*) FROM normalized WHERE (hour(wall_time)<4)<>(hour(ist)<4)
UNION ALL SELECT '06 launch moves',count(*) FROM normalized WHERE (wall_time>='2026-09-28')<>(ist>='2026-09-28')
UNION ALL SELECT '07 raw city corrections',count(*) FROM normalized WHERE original_city<>city
UNION ALL SELECT '08 exact duplicates',(SELECT count(*) FROM raw_orders)-count(*) FROM (SELECT DISTINCT * FROM raw_orders)
UNION ALL SELECT '09 duplicate IDs beyond first',count(*)-count(DISTINCT order_id) FROM raw_orders
UNION ALL SELECT '10 conflicting IDs',count(*) FROM conflicts
UNION ALL SELECT '11 unique events',count(*) FROM events
UNION ALL SELECT '12 raw test',count(*) FROM raw_orders WHERE is_test
UNION ALL SELECT '13 unique tests',count(*) FROM events WHERE is_test
UNION ALL SELECT '14 real events',count(*) FROM real_events
UNION ALL SELECT '15 real cancellations',count(*) FROM real_events WHERE status='CANCELLED'
UNION ALL SELECT '16 real refunds',count(*) FROM real_events WHERE status='REFUNDED'
UNION ALL SELECT '17 unlinked or invalid refunds',count(*) FROM real_events r LEFT JOIN delivered d ON regexp_replace(r.order_id,'-R$','')=d.order_id
  WHERE r.status='REFUNDED' AND (r.gmv>=0 OR d.order_id IS NULL OR d.customer_id<>r.customer_id OR d.refund>d.gmv)
UNION ALL SELECT '18 clean delivered',count(*) FROM delivered
UNION ALL SELECT '19 post-launch',count(*) FROM post
UNION ALL SELECT '20 incomplete or invalid sale',count(*) FROM delivered WHERE on_time IS NULL OR rider IS NULL OR arm IS NULL OR gmv<=0 OR discount NOT BETWEEN 0 AND gmv OR ist IS NULL OR city IS NULL OR revenue IS NULL
UNION ALL SELECT '21 dimension mismatch',count(*) FROM real_events e LEFT JOIN customers c USING(customer_id) LEFT JOIN riders r USING(rider_id)
 WHERE r.city IS DISTINCT FROM e.city OR c.city IS DISTINCT FROM e.city OR e.city IS NULL
UNION ALL SELECT '22 wrong fee',count(*) FROM post WHERE delivery_fee<>IF(band='Day',15,IF(arm='control',25,0))
UNION ALL SELECT '23 invalid night',count(*) FROM delivered d JOIN stores s USING(store_id) WHERE band='Night' AND (NOT launched OR NOT s.night_enabled)
UNION ALL SELECT '24 store nights',count(*) FROM store_nights
UNION ALL SELECT '25 zero-volume nights',count(*) FROM store_nights WHERE n=0
UNION ALL SELECT '26 raw missing delivered time',count(*) FROM raw_orders WHERE delivered_minutes IS NULL
UNION ALL SELECT '27 raw missing promo',count(*) FROM raw_orders WHERE promo_code IS NULL
UNION ALL SELECT '28 unexplained discounts',count(*) FROM delivered WHERE discount>0 AND promo_code IS NULL
UNION ALL SELECT '29 invalid assignments',count(*) FROM assignments a FULL JOIN customers c USING(customer_id)
 WHERE a.customer_id IS NULL OR c.customer_id IS NULL OR a.assigned_at<>DATE '2026-09-28' OR a.experiment_group NOT IN ('control','free_delivery')
UNION ALL SELECT '30 outside observation window',count(*) FROM delivered WHERE dt NOT BETWEEN DATE '2026-08-03' AND DATE '2026-11-22'
ORDER BY test;

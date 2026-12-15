-- AN01: fifteen business questions on the SC Analytics database (SQLite)
-- All data is fictional. Queries were drafted with an AI assistant (Claude) and validated against an independent recalculation and a data audit.
-- Definitions: shipped = orders.status 'shipped'; net revenue = quantity x unit_price x (1 - discount_pct), NULL discount = 0; gross margin = net revenue - quantity x unit_cost.

-- ============================================================
-- Q01. Revenue by channel  [Core; joins, aggregation, filtering]
-- Business question: Which sales channels drive 2025 revenue?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
)
SELECT channel,
       COUNT(DISTINCT order_id)      AS orders,       -- DISTINCT: an order has several lines
       SUM(quantity)                 AS units,
       ROUND(SUM(net_revenue), 2)    AS net_revenue
FROM shipped_lines
WHERE order_date BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY channel
ORDER BY net_revenue DESC;

-- ============================================================
-- Q02. Customer tiers  [Core; CASE, LEFT JOIN]
-- Business question: How many customers sit in each revenue tier?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
),
customer_rev AS (
    SELECT customer_id, SUM(net_revenue) AS rev
    FROM shipped_lines
    WHERE order_date BETWEEN '2025-01-01' AND '2025-12-31'
    GROUP BY customer_id
)
SELECT CASE WHEN r.rev >= 9000 THEN 'Platinum'
            WHEN r.rev >= 5000 THEN 'Gold'
            WHEN r.rev >= 2000 THEN 'Silver'
            WHEN r.rev >    0  THEN 'Bronze'
            ELSE 'No 2025 orders'                     -- also catches customers with no row in customer_rev (NULL)
       END AS tier,
       COUNT(*) AS customers
FROM customers c
LEFT JOIN customer_rev r ON r.customer_id = c.customer_id   -- LEFT JOIN keeps customers with no orders
GROUP BY tier
ORDER BY customers DESC;

-- ============================================================
-- Q03. Discount-heavy categories  [Core; GROUP BY, HAVING, NULL handling]
-- Business question: Which categories discount most heavily?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
)
SELECT p.category,
       COUNT(*)                             AS line_count,
       ROUND(AVG(s.discount_pct) * 100, 2)  AS avg_discount_pct   -- discount_pct is already 0 when missing
FROM shipped_lines s
JOIN products p ON p.product_id = s.product_id
WHERE s.order_date BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY p.category
HAVING AVG(s.discount_pct) * 100 > 5.65
ORDER BY avg_discount_pct DESC;

-- ============================================================
-- Q04. Segment view with unknowns  [Core; COALESCE, LEFT JOIN, avoiding double counting]
-- Business question: How much revenue sits in customers with no segment?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
),
customer_rev AS (
    SELECT customer_id, SUM(net_revenue) AS rev
    FROM shipped_lines
    WHERE order_date BETWEEN '2025-01-01' AND '2025-12-31'
    GROUP BY customer_id
)
SELECT COALESCE(c.segment, 'Unknown')       AS segment_label,
       COUNT(*)                             AS customers,          -- one row per customer, so no double counting
       ROUND(COALESCE(SUM(r.rev), 0), 2)    AS net_revenue_2025
FROM customers c
LEFT JOIN customer_rev r ON r.customer_id = c.customer_id
GROUP BY segment_label
ORDER BY net_revenue_2025 DESC;

-- ============================================================
-- Q05. Worst-margin SKUs  [Intermediate; multi-table joins, HAVING, ORDER BY with LIMIT]
-- Business question: Which high-volume SKUs earn the least margin?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
)
SELECT p.sku,
       p.product_name,
       SUM(s.quantity)                                              AS units,
       ROUND(SUM(s.net_revenue), 2)                                 AS net_revenue,
       ROUND(SUM(s.net_revenue) - SUM(s.quantity * p.unit_cost), 2) AS gross_margin,
       ROUND((SUM(s.net_revenue) - SUM(s.quantity * p.unit_cost))
             / SUM(s.net_revenue) * 100, 1)                         AS gross_margin_pct
FROM shipped_lines s
JOIN products p ON p.product_id = s.product_id
WHERE s.order_date BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY p.sku, p.product_name
HAVING SUM(s.quantity) >= 200                                       -- volume filter applies after totalling
ORDER BY gross_margin ASC, p.sku ASC
LIMIT 10;

-- ============================================================
-- Q06. Late suppliers by month  [Intermediate; dates, conditional aggregation, HAVING]
-- Business question: Which suppliers were repeatedly late in 2025?
-- ============================================================
WITH receipts AS (
    SELECT strftime('%Y-%m', s.received_date) AS month,
           su.supplier_name,
           CASE WHEN s.received_date <= s.promised_date THEN 1 ELSE 0 END AS on_time
    FROM shipments s
    JOIN suppliers su ON su.supplier_id = s.supplier_id
    WHERE s.received_date IS NOT NULL                         -- open POs have no received_date
      AND s.received_date BETWEEN '2025-01-01' AND '2025-12-31'
)
SELECT month,
       supplier_name,
       COUNT(*)                                  AS receipts,
       ROUND(100.0 * SUM(on_time) / COUNT(*), 1) AS on_time_pct
FROM receipts
GROUP BY month, supplier_name
HAVING COUNT(*) >= 5
   AND 100.0 * SUM(on_time) / COUNT(*) < 60
ORDER BY month, supplier_name;

-- ============================================================
-- Q07. Weekly demand by channel  [Intermediate; date arithmetic, GROUP BY]
-- Business question: What does weekly demand look like in the peak quarter?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
)
SELECT date(order_date, '-' || ((CAST(strftime('%w', order_date) AS INTEGER) + 6) % 7) || ' days') AS week_start,
       channel,                                               -- %w: Sunday = 0, so (+6) % 7 gives days since Monday
       SUM(quantity) AS units
FROM shipped_lines
WHERE order_date BETWEEN '2025-10-01' AND '2025-12-31'
GROUP BY week_start, channel
ORDER BY week_start, channel;

-- ============================================================
-- Q08. Customer growth  [Intermediate; CTEs, conditional aggregation]
-- Business question: Which customers grew fastest year over year?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
),
customer_year AS (
    SELECT customer_id,
           SUM(CASE WHEN order_date <  '2025-01-01' THEN net_revenue END) AS rev_2024,
           SUM(CASE WHEN order_date >= '2025-01-01' THEN net_revenue END) AS rev_2025
    FROM shipped_lines
    GROUP BY customer_id
)
SELECT customer_id,
       ROUND(rev_2024, 2)                                              AS rev_2024,
       ROUND(COALESCE(rev_2025, 0), 2)                                 AS rev_2025,
       ROUND((COALESCE(rev_2025, 0) - rev_2024) / rev_2024 * 100, 1)   AS growth_pct
FROM customer_year
WHERE rev_2024 >= 1000
  AND (COALESCE(rev_2025, 0) - rev_2024) / rev_2024 * 100 > 20
ORDER BY growth_pct DESC, customer_id;

-- ============================================================
-- Q09. Top 3 products per category  [Intermediate; window function RANK, PARTITION BY]
-- Business question: What are the bestsellers in each category?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
),
sku_units AS (
    SELECT p.category, p.sku, SUM(s.quantity) AS units
    FROM shipped_lines s
    JOIN products p ON p.product_id = s.product_id
    WHERE s.order_date BETWEEN '2025-01-01' AND '2025-12-31'
    GROUP BY p.category, p.sku
),
ranked AS (
    SELECT category, sku, units,
           RANK() OVER (PARTITION BY category ORDER BY units DESC) AS rnk   -- RANK keeps ties at the same rank
    FROM sku_units
)
SELECT category, sku, units, rnk AS rank
FROM ranked
WHERE rnk <= 3
ORDER BY category, rnk, sku;

-- ============================================================
-- Q10. Monthly revenue with a running total  [Intermediate; window SUM, LAG]
-- Business question: How did revenue build through 2025?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
),
monthly AS (
    SELECT strftime('%Y-%m', order_date) AS month, SUM(net_revenue) AS rev
    FROM shipped_lines
    WHERE order_date BETWEEN '2025-01-01' AND '2025-12-31'
    GROUP BY month
)
SELECT month,
       ROUND(rev, 2)                                                  AS net_revenue,
       ROUND(SUM(rev) OVER (ORDER BY month), 2)                       AS cumulative_revenue,   -- running total
       ROUND((rev - LAG(rev) OVER (ORDER BY month))
             / LAG(rev) OVER (ORDER BY month) * 100, 1)               AS mom_pct               -- NULL for January
FROM monthly
ORDER BY month;

-- ============================================================
-- Q11. Repeat-purchase cohorts  [Stretch; cohorts, date arithmetic, CTEs]
-- Business question: Do newly acquired customers come back?
-- ============================================================
WITH first_order AS (
    SELECT customer_id, MIN(order_date) AS first_date
    FROM orders
    WHERE status = 'shipped'
    GROUP BY customer_id
),
cohort AS (
    SELECT f.customer_id,
           strftime('%Y-%m', f.first_date) AS cohort_month,
           EXISTS (SELECT 1
                   FROM orders o2
                   WHERE o2.customer_id = f.customer_id
                     AND o2.status = 'shipped'
                     AND o2.order_date >  f.first_date
                     AND o2.order_date <= date(f.first_date, '+90 days')) AS repeated
    FROM first_order f
    WHERE f.first_date BETWEEN '2025-01-01' AND '2025-09-30'   -- leaves a full 90-day window before year end
)
SELECT cohort_month,
       COUNT(*)                                 AS cohort_size,
       SUM(repeated)                            AS repeat_customers,
       ROUND(100.0 * SUM(repeated) / COUNT(*), 1) AS repeat_rate_pct
FROM cohort
GROUP BY cohort_month
ORDER BY cohort_month;

-- ============================================================
-- Q12. Dead stock  [Intermediate; anti-join (NOT EXISTS)]
-- Business question: Which active products did not sell at all in 2025?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
)
SELECT p.sku, p.category, p.launch_date
FROM products p
WHERE p.discontinued_flag = 0
  AND NOT EXISTS (SELECT 1
                  FROM shipped_lines s
                  WHERE s.product_id = p.product_id
                    AND s.order_date BETWEEN '2025-01-01' AND '2025-12-31')
ORDER BY p.sku;

-- ============================================================
-- Q13. Cancellation risk  [Intermediate; conditional aggregation, HAVING]
-- Business question: Which repeat customers cancel too often?
-- ============================================================
SELECT customer_id,
       COUNT(*)                                                       AS orders,
       SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END)          AS cancelled_orders,
       ROUND(100.0 * SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*), 1) AS cancel_rate_pct
FROM orders
WHERE order_date BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY customer_id
HAVING COUNT(*) >= 3
   AND 100.0 * SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*) > 25
ORDER BY cancel_rate_pct DESC, customer_id;

-- ============================================================
-- Q14. Supplier concentration  [Stretch; window SUM, running share]
-- Business question: How concentrated is spend across suppliers?
-- ============================================================
WITH shipped_lines AS (
    -- one row per order line on shipped orders; a missing discount counts as 0%
    SELECT o.order_id, o.customer_id, o.order_date, o.channel,
           l.product_id, l.quantity, l.unit_price,
           COALESCE(l.discount_pct, 0) AS discount_pct,
           l.quantity * l.unit_price * (1 - COALESCE(l.discount_pct, 0)) AS net_revenue
    FROM orders o
    JOIN order_lines l ON l.order_id = o.order_id
    WHERE o.status = 'shipped'
),
supplier_cogs AS (
    SELECT su.supplier_name, SUM(s.quantity * p.unit_cost) AS cogs
    FROM shipped_lines s
    JOIN products p   ON p.product_id   = s.product_id
    JOIN suppliers su ON su.supplier_id = p.supplier_id
    WHERE s.order_date BETWEEN '2025-01-01' AND '2025-12-31'
    GROUP BY su.supplier_name
),
shares AS (
    SELECT supplier_name, cogs,
           100.0 * cogs / SUM(cogs) OVER ()                                          AS share,
           100.0 * SUM(cogs) OVER (ORDER BY cogs DESC, supplier_name) / SUM(cogs) OVER () AS cumulative
    FROM supplier_cogs
)
SELECT supplier_name,
       ROUND(cogs, 2)        AS cogs,
       ROUND(share, 1)       AS share_pct,
       ROUND(cumulative, 1)  AS cumulative_share_pct
FROM shares
WHERE cumulative - share < 80          -- keep a supplier while the share BEFORE it was under 80%
ORDER BY cogs DESC, supplier_name;

-- ============================================================
-- Q15. Open PO aging  [Core; NULL logic, CASE, date differences]
-- Business question: How late are the purchase orders still open?
-- ============================================================
SELECT CASE WHEN promised_date >= '2025-12-31'                                  THEN 'Not yet due'
            WHEN julianday('2025-12-31') - julianday(promised_date) <= 30       THEN '1-30 days late'
            WHEN julianday('2025-12-31') - julianday(promised_date) <= 60       THEN '31-60 days late'
            ELSE '61+ days late'
       END AS bucket,
       COUNT(*)         AS shipments,
       SUM(qty_ordered) AS open_units
FROM shipments
WHERE received_date IS NULL              -- open = not yet received
GROUP BY bucket
ORDER BY MIN(promised_date) DESC;


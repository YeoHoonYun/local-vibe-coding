WITH paid_orders AS (
    SELECT 
        o.customer_id,
        strftime('%Y-%m', o.ordered_at) as order_month
    FROM orders o
    JOIN payments p ON o.order_id = p.order_id
    WHERE o.ordered_at >= :start AND o.ordered_at < :end
      AND p.status = 'succeeded'
    GROUP BY o.order_id
    HAVING SUM(p.amount_krw) > 0
),
monthly_active_customers AS (
    SELECT DISTINCT 
        customer_id, 
        order_month
    FROM paid_orders
),
streak_groups AS (
    SELECT 
        customer_id,
        (CAST(substr(order_month, 1, 4) AS INTEGER) * 12 + CAST(substr(order_month, 6, 2) AS INTEGER)) - 
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_month) as grp
    FROM monthly_active_customers
),
customer_streaks AS (
    SELECT 
        customer_id,
        COUNT(*) as streak_len
    FROM streak_groups
    GROUP BY customer_id, grp
),
max_customer_streaks AS (
    SELECT 
        customer_id,
        MAX(streak_len) as max_streak
    FROM customer_streaks
    GROUP BY customer_id
)
SELECT 
    max_streak as streak_len, 
    COUNT(*) as customers
FROM max_customer_streaks
GROUP BY max_streak
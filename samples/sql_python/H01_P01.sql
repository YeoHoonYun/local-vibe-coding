WITH paid_orders AS (
    SELECT o.order_id
    FROM orders o
    JOIN payments p ON o.order_id = p.order_id
    WHERE o.ordered_at >= :start AND o.ordered_at < :end
      AND p.status = 'succeeded'
    GROUP BY o.order_id
    HAVING SUM(p.amount_krw) > 0
),
item_metrics AS (
    SELECT 
        oi.product_id,
        oi.item_id,
        (oi.quantity * oi.unit_price_krw - oi.discount_krw) AS revenue,
        (oi.quantity * oi.unit_cost_krw) AS cost,
        oi.quantity,
        oi.unit_cost_krw
    FROM order_items oi
    JOIN paid_orders po ON oi.order_id = po.order_id
),
return_metrics AS (
    SELECT 
        item_id, 
        SUM(quantity) AS returned_qty, 
        SUM(refund_krw) AS total_refund
    FROM returns
    WHERE status = 'approved'
    GROUP BY item_id
),
category_stats AS (
    SELECT 
        p.category_id,
        c.category_name,
        SUM(im.revenue - COALESCE(rm.total_refund, 0)) AS net_revenue,
        SUM((im.revenue - COALESCE(rm.total_refund, 0)) - ((im.quantity - COALESCE(rm.returned_qty, 0)) * im.unit_cost_krw)) AS net_margin
    FROM item_metrics im
    JOIN products p ON im.product_id = p.product_id
    JOIN categories c ON p.category_id = c.category_id
    LEFT JOIN return_metrics rm ON im.item_id = rm.item_id
    GROUP BY p.category_id, c.category_name
)
SELECT 
    category_id, 
    category_name, 
    net_revenue, 
    net_margin, 
    (net_margin * 100.0 / NULLIF(net_revenue, 0)) AS margin_rate_pct,
    DENSE_RANK() OVER (ORDER BY net_margin DESC) AS margin_rank
FROM category_stats
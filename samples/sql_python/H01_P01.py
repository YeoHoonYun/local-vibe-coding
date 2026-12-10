def solve(t, params):
    import pandas as pd
    import numpy as np

    start = params['start']
    end = params['end']

    # 1. Filter orders by date
    orders = t['orders'].copy()
    orders = orders[(orders['ordered_at'] >= start) & (orders['ordered_at'] < end)]

    # 2. Identify paid orders (amount_krw > 0 and status='succeeded')
    payments = t['payments'].copy()
    paid_order_ids = payments[payments['status'] == 'succeeded'].groupby('order_id')['amount_krw'].sum()
    paid_order_ids = paid_order_ids[paid_order_ids > 0].index
    
    orders = orders[orders['order_id'].isin(paid_order_ids)]

    # 3. Calculate item-level metrics
    items = t['order_items'].copy()
    items = items.merge(orders[['order_id']], on='order_id')
    
    # Revenue and Cost
    items['revenue'] = items['quantity'] * items['unit_price_krw'] - items['discount_krw']
    items['cost'] = items['quantity'] * items['unit_cost_krw']

    # 4. Handle Returns (approved only)
    returns = t['returns'].copy()
    approved_returns = returns[returns['status'] == 'approved'].groupby('item_id').agg({
        'quantity': 'sum',
        'refund_krw': 'sum'
    }).reset_index()
    
    items = items.merge(approved_returns, on='item_id', how='left', suffixes=('', '_ret'))
    items['quantity_ret'] = items['quantity_ret'].fillna(0)
    items['refund_krw'] = items['refund_krw'].fillna(0)

    # Net metrics
    # Net Revenue = Revenue - Refund
    items['net_revenue'] = items['revenue'] - items['refund_krw']
    # Net Quantity = Quantity - Return Quantity
    items['net_qty'] = items['quantity'] - items['quantity_ret']
    # Net Cost = Net Quantity * unit_cost_krw
    items['net_cost'] = items['net_qty'] * items['unit_cost_krw']
    # Net Margin = Net Revenue - Net Cost
    items['net_margin'] = items['net_revenue'] - items['net_cost']

    # 5. Aggregate by Category
    items = items.merge(t['products'][['product_id', 'category_id']], on='product_id')
    cat_metrics = items.groupby('category_id').agg({
        'net_revenue': 'sum',
        'net_margin': 'sum'
    }).reset_index()

    # Merge category names
    cat_metrics = cat_metrics.merge(t['categories'][['category_id', 'category_name']], on='category_id')

    # 6. Calculate Margin Rate and Rank
    cat_metrics['margin_rate_pct'] = (cat_metrics['net_margin'] / cat_metrics['net_revenue']) * 100
    cat_metrics['margin_rank'] = cat_metrics['net_margin'].rank(method='dense', ascending=False)

    # Final selection
    result = cat_metrics[['category_id', 'category_name', 'net_revenue', 'net_margin', 'margin_rate_pct', 'margin_rank']]
    return result
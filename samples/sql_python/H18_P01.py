def solve(t, params):
    import pandas as pd
    import numpy as np

    start = params['start']
    end = params['end']

    # 1. Filter orders within the period
    orders = t['orders'].copy()
    orders = orders[(orders['ordered_at'] >= start) & (orders['ordered_at'] < end)]

    # 2. Identify paid orders (amount_krw > 0 and status = 'succeeded')
    payments = t['payments'].copy()
    # Aggregate payments by order_id to ensure we check the total amount per order
    paid_sums = payments[payments['status'] == 'succeeded'].groupby('order_id')['amount_krw'].sum()
    paid_orders_ids = paid_sums[paid_sums > 0].index

    # Filter orders to only those that are paid
    paid_orders = orders[orders['order_id'].isin(paid_orders_ids)].copy()

    # 3. Extract customer and month (YYYY-MM)
    paid_orders['month'] = paid_orders['ordered_at'].str[:7]
    cust_months = paid_orders[['customer_id', 'month']].drop_duplicates()

    # 4. Calculate longest streak for each customer
    # Convert months to a sequence of integers for easier streak calculation
    # We use pd.to_datetime to handle month indexing generically
    cust_months['month_dt'] = pd.to_datetime(cust_months['month'] + '-01')
    # Convert date to a continuous month index (total months from a reference date)
    cust_months['month_idx'] = (cust_months['month_dt'].dt.year * 12 + cust_months['month_dt'].dt.month)

    cust_months = cust_months.sort_values(['customer_id', 'month_idx'])

    def get_max_streak(group):
        if len(group) == 0: return 0
        sorted_vals = group['month_idx'].tolist()
        max_s = 1
        curr_s = 1
        for i in range(1, len(sorted_vals)):
            if sorted_vals[i] == sorted_vals[i-1] + 1:
                curr_s += 1
            else:
                max_s = max(max_s, curr_s)
                curr_s = 1
        return max(max_s, curr_s)

    # Group by customer and find the longest streak
    streaks = cust_months.groupby('customer_id').apply(get_max_streak).reset_index(name='streak_len')

    # 5. Distribution of streak lengths
    result = streaks.groupby('streak_len')['customer_id'].count().reset_index(name='customers')
    
    return result[['streak_len', 'customers']]
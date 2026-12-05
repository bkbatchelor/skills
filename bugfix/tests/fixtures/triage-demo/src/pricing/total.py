def order_total(items, discount_percent):
    subtotal = sum(price * qty for price, qty in items)
    return round(subtotal * (1 - discount_percent / 100), 2)

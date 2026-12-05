def confirmation_line(items):
    total = sum(price * qty for price, qty in items)
    return f"Order total: {total:.2f}"

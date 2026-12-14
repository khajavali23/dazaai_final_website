"""Small helpers that many apps can use."""


def rupees(amount):
    """Example: 40000 -> ₹40,000.00"""
    return f"₹{amount:,.2f}"

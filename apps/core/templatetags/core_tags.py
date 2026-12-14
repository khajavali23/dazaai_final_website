"""Small tools for HTML pages. Use {% load core_tags %} first."""
from django import template

from apps.core import utils

register = template.Library()


@register.filter
def rupees(amount):
    """{{ payment.amount|rupees }} -> ₹10,000.00"""
    return utils.rupees(amount)

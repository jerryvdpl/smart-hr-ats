from django import template

register = template.Library()


@register.filter
def abs_value(value):
    """Return the absolute value of a number."""
    try:
        return abs(value)
    except (TypeError, ValueError):
        return value


@register.filter(name='abs')
def abs_filter(value):
    """Alias for abs_value - returns the absolute value of a number."""
    try:
        return abs(value)
    except (TypeError, ValueError):
        return value

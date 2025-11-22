from django import template

register = template.Library()

@register.filter
def split(value, delimiter):
    """Filtro para dividir una cadena por un delimitador"""
    if value:
        return value.split(delimiter)
    return []

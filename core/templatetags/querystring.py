from django import template

register = template.Library()


@register.simple_tag
def query_transform(request, key, value):
    query = request.GET.copy()
    query[key] = value
    return query.urlencode()

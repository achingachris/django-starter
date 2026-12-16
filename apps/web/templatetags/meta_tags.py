from django import template
from django.conf import settings
from django.templatetags.static import static

from apps.web import meta

register = template.Library()


@register.filter
def get_title(project_meta, page_title=None):
    if page_title:
        return "{} | {}".format(page_title, project_meta["NAME"])
    else:
        return project_meta["TITLE"]


@register.filter
def with_site_name(text, project_meta):
    """The page title for <title>: ``text`` followed by the site name, or the site's default title.

    Used with ``{% filter %}`` around the ``page_title`` block in web/base.html, so a template that overrides
    the block (or a view that passes ``page_title``) gets the site name appended without repeating it.
    """
    return get_title(project_meta, str(text).strip())


@register.filter
def get_description(project_meta, page_description=None):
    return page_description or project_meta["DESCRIPTION"]


@register.filter
def get_image_url(project_meta, page_image=None):
    image = page_image or project_meta["IMAGE"]
    if not image or image.startswith(("http://", "https://")):
        return image
    # local media urls become absolute; anything else is treated as a static path
    if image.startswith(settings.MEDIA_URL):
        return meta.absolute_url(image)
    return meta.absolute_url(static(image))


@register.simple_tag
def absolute_url(path):
    return meta.absolute_url(path)

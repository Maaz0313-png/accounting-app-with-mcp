import json
from pathlib import Path

from django import template
from django.conf import settings
from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.exceptions import ImproperlyConfigured
from django.utils.html import format_html, format_html_join

register = template.Library()


@register.simple_tag
def vite_asset_tags():
    if settings.VITE_DEV_SERVER:
        return format_html(
            '<script type="module" src="http://localhost:5173/@vite/client"></script>\n'
            '<script type="module" src="http://localhost:5173/src/main.tsx"></script>'
        )

    manifest_path = Path(settings.BASE_DIR) / 'frontend' / 'dist' / '.vite' / 'manifest.json'
    if not manifest_path.is_file():
        raise ImproperlyConfigured(
            'Frontend build manifest is missing. Run "npm run build" in frontend/.'
        )

    with manifest_path.open(encoding='utf-8') as manifest_file:
        manifest = json.load(manifest_file)

    entry = manifest.get('src/main.tsx')
    if entry is None:
        raise ImproperlyConfigured('Frontend build manifest is missing the src/main.tsx entry.')

    tags = [
        format_html('<link rel="stylesheet" href="{}">', staticfiles_storage.url(path))
        for path in entry.get('css', [])
    ]
    tags.append(
        format_html(
            '<script type="module" src="{}"></script>',
            staticfiles_storage.url(entry['file']),
        )
    )
    return format_html_join('\n', '{}', ((tag,) for tag in tags))

"""
URL configuration for ledgermcp project.
"""
from django.contrib import admin
from django.urls import include, path

import mcpapp.views as mcpapp_views
from mcpapp.oauth import OrganizationAuthorizationView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('o/authorize/', OrganizationAuthorizationView.as_view()),
    path('o/', include('oauth2_provider.urls', namespace='oauth2_provider')),
    path('api/', include('api_urls')),
    path('mcp/', include('mcpapp.urls')),
    path('.well-known/oauth-protected-resource', mcpapp_views.protected_resource_metadata),
    path('', include('accounts.urls')),
]
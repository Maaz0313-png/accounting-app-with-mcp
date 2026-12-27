"""
URL configuration for ledgermcp project.
"""
from django.contrib import admin
from django.urls import include, path
from django_ratelimit.decorators import ratelimit
from oauth2_provider.views import DynamicClientRegistrationView, OAuthServerMetadataView

import mcpapp.views as mcpapp_views
from mcpapp.oauth import OrganizationAuthorizationView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('.well-known/oauth-authorization-server', OAuthServerMetadataView.as_view()),
    path('.well-known/openid-configuration', OAuthServerMetadataView.as_view()),
    path('o/authorize/', OrganizationAuthorizationView.as_view()),
    path('o/register/', ratelimit(key='ip', rate='10/m', method='POST', block=True)(DynamicClientRegistrationView.as_view())),
    path('o/', include('oauth2_provider.urls', namespace='oauth2_provider')),
    path('api/', include('api_urls')),
    path('.well-known/oauth-protected-resource', mcpapp_views.protected_resource_metadata),
    path('.well-known/oauth-protected-resource/mcp', mcpapp_views.protected_resource_metadata),
    path('', include('accounts.urls')),
]
from django.http import HttpResponseForbidden
from oauth2_provider.oauth2_validators import OAuth2Validator
from oauth2_provider.views.base import AuthorizationView

from accounts.models import Membership


class OrganizationOAuth2Validator(OAuth2Validator):
    def validate_scopes(self, client_id, scopes, client, request, *args, **kwargs):
        scopes = scopes.split() if isinstance(scopes, str) else list(scopes)
        organization_scopes = {scope for scope in scopes if scope.startswith("org:")}
        if any(not scope[4:].isdigit() for scope in organization_scopes):
            return False
        regular_scopes = [scope for scope in scopes if scope not in organization_scopes]
        return super().validate_scopes(client_id, regular_scopes, client, request, *args, **kwargs)


class OrganizationAuthorizationView(AuthorizationView):
    def form_valid(self, form):
        if not form.cleaned_data.get("allow"):
            return super().form_valid(form)

        memberships = Membership.objects.filter(user=self.request.user)
        organization_id = self.request.session.get("org_id")
        if not memberships.filter(organization_id=organization_id).exists():
            available_org_ids = list(memberships.values_list("organization_id", flat=True)[:2])
            if len(available_org_ids) != 1:
                return HttpResponseForbidden("Select an organization before authorizing this client.")
            organization_id = available_org_ids[0]

        scopes = [
            scope for scope in (form.cleaned_data.get("scope") or "").split()
            if not scope.startswith("org:")
        ]
        scopes.append(f"org:{organization_id}")
        form.cleaned_data["scope"] = " ".join(scopes)
        return super().form_valid(form)
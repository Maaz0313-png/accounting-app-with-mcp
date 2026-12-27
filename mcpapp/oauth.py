from django.http import HttpResponseForbidden
from oauth2_provider.views.base import AuthorizationView

from accounts.models import Membership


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
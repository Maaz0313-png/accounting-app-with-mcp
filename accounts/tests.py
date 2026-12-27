import json
import re

from django.test import Client, TestCase

from .models import User


class BrowserCsrfTest(TestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username="csrf-user",
			email="csrf@example.com",
			password="ValidPassword123!",
		)
		self.client = Client(enforce_csrf_checks=True)

	def _page_csrf_token(self, path):
		response = self.client.get(path)
		self.assertEqual(response.status_code, 200)
		page_json = re.search(
			rb'<script data-page="app" type="application/json">(.*?)</script>',
			response.content,
		)
		self.assertIsNotNone(page_json)
		page = json.loads(page_json.group(1))
		return page["props"]["csrfToken"]

	def test_login_form_csrf_token_is_accepted(self):
		csrf_token = self._page_csrf_token("/login/")
		response = self.client.post(
			"/login/",
			{"email": self.user.email, "password": "ValidPassword123!", "csrfmiddlewaretoken": csrf_token},
		)
		self.assertEqual(response.status_code, 302)

	def test_mfa_form_csrf_token_is_accepted(self):
		csrf_token = self._page_csrf_token("/mfa/")
		response = self.client.post(
			"/mfa/",
			{"code": "000000", "csrfmiddlewaretoken": csrf_token},
		)
		self.assertEqual(response.status_code, 302)

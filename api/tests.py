from django.contrib.auth.models import User
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from api.models import Company, KBEntry, QueryLog


class TeamBoardAPITests(APITestCase):
    """End-to-end tests for TeamBoard B2B Knowledge Base API endpoints."""

    def setUp(self):
        self.register_url = reverse('auth-register')
        self.login_url = reverse('auth-login')
        self.query_url = reverse('kb-query')
        self.usage_url = reverse('admin-usage-summary')

        call_command('seed_kb')

    def test_register_creates_company_via_signal_and_ignores_role(self):
        payload = {
            'username': 'acmecorp',
            'password': 'securepass123',
            'company_name': 'Acme Corp',
            'email': 'dev@acmecorp.com',
            'role': 'admin',  # must be ignored; always defaults to CLIENT
        }
        response = self.client.post(self.register_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['username'], 'acmecorp')
        self.assertEqual(response.data['company_name'], 'Acme Corp')
        self.assertTrue(response.data['api_key'])
        self.assertTrue(response.data['access'])

        user = User.objects.get(username='acmecorp')
        self.assertEqual(user.company.company_name, 'Acme Corp')
        self.assertEqual(user.company.role, Company.Role.CLIENT)
        self.assertEqual(user.company.api_key, response.data['api_key'])

    def test_register_duplicate_username_returns_400(self):
        payload = {
            'username': 'acmecorp',
            'password': 'securepass123',
            'company_name': 'Acme Corp',
            'email': 'dev@acmecorp.com',
        }
        self.client.post(self.register_url, payload, format='json')
        duplicate = self.client.post(self.register_url, payload, format='json')

        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_success_and_invalid_credentials(self):
        self.client.post(
            self.register_url,
            {
                'username': 'betacorp',
                'password': 'Password123!',
                'company_name': 'Beta Corp',
                'email': 'ops@betacorp.com',
            },
            format='json',
        )

        ok_resp = self.client.post(
            self.login_url,
            {'username': 'betacorp', 'password': 'Password123!'},
            format='json',
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)
        self.assertIn('access', ok_resp.data)
        self.assertEqual(ok_resp.data['company_name'], 'Beta Corp')
        self.assertTrue(ok_resp.data['api_key'])

        bad_resp = self.client.post(
            self.login_url,
            {'username': 'betacorp', 'password': 'wrongpassword'},
            format='json',
        )
        self.assertEqual(bad_resp.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn('detail', bad_resp.data)

    def test_kb_query_requires_auth_and_valid_search(self):
        no_auth = self.client.post(self.query_url, {'search': 'select_related'}, format='json')
        self.assertEqual(no_auth.status_code, status.HTTP_401_UNAUTHORIZED)

        reg = self.client.post(
            self.register_url,
            {
                'username': 'gammacorp',
                'password': 'Password123!',
                'company_name': 'Gamma Corp',
                'email': 'eng@gammacorp.com',
            },
            format='json',
        )
        token = reg.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        blank_resp = self.client.post(self.query_url, {'search': '   '}, format='json')
        self.assertEqual(blank_resp.status_code, status.HTTP_400_BAD_REQUEST)

        missing_resp = self.client.post(self.query_url, {}, format='json')
        self.assertEqual(missing_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_kb_query_matches_and_logs_even_zero_results(self):
        reg1 = self.client.post(
            self.register_url,
            {
                'username': 'company1',
                'password': 'Password123!',
                'company_name': 'Company One',
                'email': 'one@example.com',
            },
            format='json',
        )
        company1 = User.objects.get(username='company1').company
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg1.data['access']}")

        # Match multiple entries (case-insensitive)
        resp_match = self.client.post(
            self.query_url,
            {'search': 'select_related'},
            format='json',
        )
        self.assertEqual(resp_match.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_match.data['search'], 'select_related')
        self.assertGreaterEqual(resp_match.data['count'], 2)
        self.assertEqual(len(resp_match.data['results']), resp_match.data['count'])
        self.assertIsInstance(resp_match.data['results'][0]['id'], str)

        # Zero matches still returns 200 and writes QueryLog
        resp_zero = self.client.post(
            self.query_url,
            {'search': 'nonexistent_xyz_term_999'},
            format='json',
        )
        self.assertEqual(resp_zero.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_zero.data['count'], 0)
        self.assertEqual(resp_zero.data['results'], [])

        self.assertEqual(QueryLog.objects.filter(company=company1).count(), 2)
        zero_log = QueryLog.objects.get(company=company1, search_term='nonexistent_xyz_term_999')
        self.assertEqual(zero_log.results_count, 0)

    def test_admin_usage_summary_permissions_and_aggregations(self):
        reg_client = self.client.post(
            self.register_url,
            {
                'username': 'clientuser',
                'password': 'Password123!',
                'company_name': 'Client Co',
                'email': 'client@example.com',
            },
            format='json',
        )
        reg_other = self.client.post(
            self.register_url,
            {
                'username': 'otheruser',
                'password': 'Password123!',
                'company_name': 'Other Co',
                'email': 'other@example.com',
            },
            format='json',
        )
        reg_admin = self.client.post(
            self.register_url,
            {
                'username': 'platformadmin',
                'password': 'Password123!',
                'company_name': 'TeamBoard Admin',
                'email': 'admin@teamboard.io',
            },
            format='json',
        )

        # Unauthenticated -> 401
        self.assertEqual(self.client.get(self.usage_url).status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular client -> 403
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg_client.data['access']}")
        self.assertEqual(self.client.get(self.usage_url).status_code, status.HTTP_403_FORBIDDEN)

        # Make some queries across two companies
        self.client.post(self.query_url, {'search': 'select_related'}, format='json')
        self.client.post(self.query_url, {'search': 'select_related'}, format='json')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg_other.data['access']}")
        self.client.post(self.query_url, {'search': 'JWT'}, format='json')

        # Promote platformadmin Company role to ADMIN (even with is_staff=False)
        admin_user = User.objects.get(username='platformadmin')
        self.assertFalse(admin_user.is_staff)
        admin_user.company.role = Company.Role.ADMIN
        admin_user.company.save(update_fields=['role'])

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg_admin.data['access']}")
        resp = self.client.get(self.usage_url)

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['total_queries'], 3)
        self.assertEqual(resp.data['active_companies'], 2)
        self.assertEqual(
            resp.data['top_search_terms'],
            [
                {'search_term': 'select_related', 'count': 2},
                {'search_term': 'JWT', 'count': 1},
            ],
        )

    def test_seed_kb_is_idempotent(self):
        initial_count = KBEntry.objects.count()
        self.assertGreaterEqual(initial_count, 10)
        call_command('seed_kb')
        self.assertEqual(KBEntry.objects.count(), initial_count)

from django.core.management.base import BaseCommand

from api.models import KBEntry

SEED_ENTRIES = [
    {
        'question': 'What is select_related in Django ORM?',
        'answer': (
            'select_related performs a SQL JOIN and fetches related ForeignKey or '
            'OneToOneField objects in a single database query, preventing the N+1 query problem.'
        ),
        'category': KBEntry.Category.DATABASE,
    },
    {
        'question': 'When should I use select_related vs prefetch_related in Django?',
        'answer': (
            'Use select_related for single-valued relationships (ForeignKey, OneToOneField) '
            'via SQL JOINs, and prefetch_related for multi-valued relationships (ManyToManyField, reverse ForeignKey).'
        ),
        'category': KBEntry.Category.DATABASE,
    },
    {
        'question': 'How does transaction.atomic() work in Django?',
        'answer': (
            'transaction.atomic() wraps database operations in a single atomic transaction block. '
            'If an exception is raised inside the block, all database changes are rolled back together.'
        ),
        'category': KBEntry.Category.DATABASE,
    },
    {
        'question': 'Why combine select_related with transaction.atomic() in high-concurrency APIs?',
        'answer': (
            'Using transaction.atomic() with select_for_update and select_related ensures '
            'consistent reads and atomic writes when updating related rows concurrently.'
        ),
        'category': KBEntry.Category.DATABASE,
    },
    {
        'question': 'What is a JWT token and how does JWT authentication work?',
        'answer': (
            'A JSON Web Token (JWT) is a signed, stateless credential sent in the Authorization '
            'Bearer header. The server verifies its signature on each request without querying session storage.'
        ),
        'category': KBEntry.Category.API,
    },
    {
        'question': 'How do I configure JWT authentication globally in Django REST Framework?',
        'answer': (
            'Set DEFAULT_AUTHENTICATION_CLASSES to JWTAuthentication and DEFAULT_PERMISSION_CLASSES '
            'to IsAuthenticated in REST_FRAMEWORK settings, then exempt public endpoints explicitly.'
        ),
        'category': KBEntry.Category.API,
    },
    {
        'question': 'What is the difference between 401 Unauthorized and 403 Forbidden in REST APIs?',
        'answer': (
            '401 Unauthorized means the request lacks valid authentication credentials such as a JWT token. '
            '403 Forbidden means the client is authenticated, but lacks permission for the resource.'
        ),
        'category': KBEntry.Category.API,
    },
    {
        'question': 'When should I use Q objects in Django?',
        'answer': (
            'Use Q objects to compose complex SQL queries with OR, AND, and NOT logic, such as '
            'searching multiple fields with Q(question__icontains=term) | Q(answer__icontains=term).'
        ),
        'category': KBEntry.Category.FRAMEWORK,
    },
    {
        'question': 'How do Django signals work for post_save automation?',
        'answer': (
            'A post_save signal receiver runs automatically after a model save() completes. '
            'Connect signal handlers in AppConfig.ready() so they register once at startup.'
        ),
        'category': KBEntry.Category.FRAMEWORK,
    },
    {
        'question': 'How do custom DRF permissions work with BasePermission?',
        'answer': (
            'Subclass rest_framework.permissions.BasePermission and override has_permission(request, view) '
            'to enforce role-based access control before the view handler executes.'
        ),
        'category': KBEntry.Category.FRAMEWORK,
    },
    {
        'question': 'How do I run PostgreSQL in Docker for local Django development?',
        'answer': (
            'Define a postgres service in docker-compose.yml, pass POSTGRES_DB, POSTGRES_USER, and '
            'POSTGRES_PASSWORD via a .env file, and mount a named volume for persistent storage.'
        ),
        'category': KBEntry.Category.CLOUD,
    },
    {
        'question': 'Why should database credentials be stored in a .env file instead of settings.py?',
        'answer': (
            'Storing secrets and database credentials in .env keeps sensitive configuration out of '
            'version control and lets each environment (dev, staging, production) inject its own values.'
        ),
        'category': KBEntry.Category.CLOUD,
    },
    {
        'question': 'What is the purpose of an API key in a B2B SaaS platform?',
        'answer': (
            'An API key is a server-issued credential generated with secrets.token_urlsafe that uniquely '
            'identifies a customer company so clients cannot spoof another company ID.'
        ),
        'category': KBEntry.Category.GENERAL,
    },
    {
        'question': 'Why should API platforms log queries that return zero results?',
        'answer': (
            'Usage-based billing counts every query executed against the platform regardless of match count, '
            'and zero-result logs highlight knowledge gaps in the curated database.'
        ),
        'category': KBEntry.Category.GENERAL,
    },
]


class Command(BaseCommand):
    help = 'Seed the Knowledge Base with curated technical Q&A entries.'

    def handle(self, *args, **options):
        created_count = 0
        for item in SEED_ENTRIES:
            _, created = KBEntry.objects.get_or_create(
                question=item['question'],
                defaults={
                    'answer': item['answer'],
                    'category': item['category'],
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete: {created_count} new entries added '
                f'({KBEntry.objects.count()} total KB entries).'
            )
        )

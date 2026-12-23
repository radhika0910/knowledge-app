from django.contrib.auth.models import User
from rest_framework import serializers

from .models import KBEntry


class RegisterSerializer(serializers.Serializer):
    """Validates company registration input."""

    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=1)
    company_name = serializers.CharField(max_length=255)
    email = serializers.EmailField(required=False, allow_blank=True, default='')

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('A user with that username already exists.')
        return value

    def validate_company_name(self, value):
        stripped = value.strip()
        if not stripped:
            raise serializers.ValidationError('Company name cannot be blank.')
        return stripped


class LoginSerializer(serializers.Serializer):
    """Validates company login credentials."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class KBQuerySerializer(serializers.Serializer):
    """Validates knowledge base search input."""

    search = serializers.CharField(allow_blank=True)

    def validate_search(self, value):
        stripped = value.strip()
        if not stripped:
            raise serializers.ValidationError('Search term cannot be blank.')
        return stripped


class KBEntrySerializer(serializers.ModelSerializer):
    """Serializes matching KBEntry records for query responses."""

    id = serializers.SerializerMethodField()

    class Meta:
        model = KBEntry
        fields = ['id', 'question', 'answer', 'category']

    def get_id(self, obj):
        return str(obj.id)

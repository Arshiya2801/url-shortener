from rest_framework import serializers
from django.conf import settings
from django.core.validators import URLValidator

from UrlShortener_urls.models import Url, Visit, Analytics

class CreateShortUrlSerializer(serializers.Serializer):
    url = serializers.CharField(
        max_length=Url._meta.get_field("url").max_length,
        validators=[URLValidator(schemes=["http", "https"])],
    )
    hash = serializers.RegexField(
        regex=r"^\w+\Z",
        max_length=settings.SHORTEN_MAX_LENTH,
        required=False,
        allow_blank=True,
    )


class UrlModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Url
        fields = (
            'id',
            'uuid',
            'url',
            'shorten_url',
            'hash',
            'created_at'
        )


class AnalyticsModelSerializer(serializers.ModelSerializer):
    class Meta:
        fields = (
            'id',
            'uuid',
            'total_visit',
            'desktop_visit',
            'mobile_visit',
            'other_devices_visit',
            'chrome_visit',
            'firefox_visit',
            'other_explorers_visit',
            'unique_visitor',
            'unique_desktop_visitor',
            'unique_mobile_visitor',
            'unique_other_devices_visitor',
            'unique_chrome_visitor',
            'unique_firefox_visitor',
            'unique_other_explorers_visitor',
            'created_at'
        )

        model = Analytics

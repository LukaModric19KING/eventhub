from typing import Any

from rest_framework import serializers

from django.utils.translation import gettext_lazy as _

from apps.auths.models import User
from apps.bookings.models import Booking
from apps.events.models import TOPIC_SLUG_LENGTH, Event
from apps.pagination import MAX_PAGE_SIZE
from apps.reviews.models import MAX_RATING, MIN_RATING

SEARCH_LENGTH = 200


class PaginationIntegerField(serializers.IntegerField):
    """Keep validation consistent with DRF's raw page-number parsing."""

    def to_internal_value(self, data: Any) -> int:
        if isinstance(data, str) and not data.isdecimal():
            self.fail("invalid")
        return super().to_internal_value(data)


class CollectionQuerySerializer(serializers.Serializer):
    format = serializers.ChoiceField(choices=["json", "api"], required=False)
    page = PaginationIntegerField(min_value=1, required=False)
    page_size = PaginationIntegerField(min_value=1, max_value=MAX_PAGE_SIZE, required=False)

    def to_internal_value(self, data: Any) -> dict:
        # Query parameters are values, not HTML checkboxes: an omitted boolean
        # filter must remain absent rather than silently becoming False.
        return super().to_internal_value(data.dict() if hasattr(data, "dict") else data)

    def validate(self, attrs: dict) -> dict:
        unknown = set(self.initial_data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError(
                {key: _("Unknown query parameter.") for key in sorted(unknown)}
            )
        if hasattr(self.initial_data, "lists"):
            repeated = [key for key, values in self.initial_data.lists() if len(values) > 1]
            if repeated:
                raise serializers.ValidationError(
                    {key: _("Repeated query parameters are not supported.") for key in repeated}
                )
        for lower, upper in [("starts_after", "starts_before"), ("min_rating", "max_rating")]:
            if lower in attrs and upper in attrs and attrs[lower] > attrs[upper]:
                raise serializers.ValidationError(
                    {upper: _("Lower bound must not exceed upper bound.")}
                )
        return attrs


class SearchQuerySerializer(CollectionQuerySerializer):
    search = serializers.CharField(max_length=SEARCH_LENGTH, required=False)


class UserQuerySerializer(SearchQuerySerializer):
    is_active = serializers.BooleanField(required=False)
    preferred_language = serializers.ChoiceField(choices=User.Language.choices, required=False)


class VenueQuerySerializer(SearchQuerySerializer):
    is_active = serializers.BooleanField(required=False)
    min_capacity = serializers.IntegerField(min_value=1, required=False)


class ClosureQuerySerializer(SearchQuerySerializer):
    venue = serializers.IntegerField(min_value=1, required=False)
    starts_after = serializers.DateTimeField(required=False)
    starts_before = serializers.DateTimeField(required=False)


class EventQuerySerializer(SearchQuerySerializer):
    venue = serializers.IntegerField(min_value=1, required=False)
    status = serializers.ChoiceField(choices=Event.Status.choices, required=False)
    starts_after = serializers.DateTimeField(required=False)
    starts_before = serializers.DateTimeField(required=False)
    topic = serializers.SlugField(max_length=TOPIC_SLUG_LENGTH, required=False)
    min_available = serializers.IntegerField(min_value=0, required=False)
    ordering = serializers.ChoiceField(
        choices=["starts_at", "-starts_at", "-average_rating"], required=False
    )


class BookingQuerySerializer(CollectionQuerySerializer):
    event = serializers.IntegerField(min_value=1, required=False)
    status = serializers.ChoiceField(choices=Booking.Status.choices, required=False)


class ReviewQuerySerializer(SearchQuerySerializer):
    event = serializers.IntegerField(min_value=1, required=False)
    min_rating = serializers.IntegerField(
        min_value=MIN_RATING, max_value=MAX_RATING, required=False
    )
    max_rating = serializers.IntegerField(
        min_value=MIN_RATING, max_value=MAX_RATING, required=False
    )

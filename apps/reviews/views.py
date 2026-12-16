from django.db.models import QuerySet

from apps.events.models import Event
from apps.filters import ReviewQuerySerializer
from apps.reviews.models import Review
from apps.reviews.permissions import ReviewPermission
from apps.reviews.serializers import ReviewReadSerializer, ReviewWriteSerializer
from apps.reviews.services import save_review
from apps.views import ResourceViewSet


class ReviewViewSet(ResourceViewSet):
    permission_classes = [ReviewPermission]
    read_serializer_class = ReviewReadSerializer
    write_serializer_class = ReviewWriteSerializer
    query_serializer_class = ReviewQuerySerializer
    filter_fields = {"event": "event_id", "min_rating": "rating__gte", "max_rating": "rating__lte"}
    search_fields = ("body_en", "body_ru", "body_kk")
    save_service = staticmethod(save_review)

    def get_queryset(self) -> QuerySet[Review]:
        queryset = Review.objects.select_related("event", "author")
        return (
            queryset
            if self.request.user.is_authenticated and self.request.user.is_staff
            else queryset.filter(event__status=Event.Status.COMPLETED)
        )

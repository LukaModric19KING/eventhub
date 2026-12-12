from apps.events.models import Event
from apps.reviews.models import Review
from apps.reviews.permissions import ReviewPermission
from apps.reviews.serializers import ReviewSerializer
from apps.reviews.services import save_review
from apps.views import ResourceViewSet


class ReviewViewSet(ResourceViewSet):
    permission_classes = [ReviewPermission]
    serializer_class = ReviewSerializer
    save_service = staticmethod(save_review)

    def get_queryset(self):
        queryset = Review.objects.select_related("event", "author")
        return (
            queryset
            if self.request.user.is_authenticated and self.request.user.is_staff
            else queryset.filter(event__status=Event.Status.COMPLETED)
        )

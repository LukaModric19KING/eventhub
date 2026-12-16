from rest_framework.routers import SimpleRouter

from django.contrib import admin
from django.urls import include, path

from apps.auths.views import HeaderTokenRefreshView, UserViewSet
from apps.bookings.views import BookingViewSet
from apps.events.views import EventViewSet, TopicViewSet
from apps.reviews.views import ReviewViewSet
from apps.venues.views import ClosureViewSet, VenueViewSet

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auths/v1/token/refresh", HeaderTokenRefreshView.as_view()),
]
for app, registrations in [
    ("auths", [("users", UserViewSet)]),
    ("venues", [("venues", VenueViewSet), ("closures", ClosureViewSet)]),
    ("events", [("events", EventViewSet), ("topics", TopicViewSet)]),
    ("bookings", [("bookings", BookingViewSet)]),
    ("reviews", [("reviews", ReviewViewSet)]),
]:
    router = SimpleRouter(trailing_slash=False)
    for name, view in registrations:
        router.register(name, view, basename=name)
    urlpatterns.append(path(f"api/{app}/v1/", include(router.urls)))

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


class EventHubPagination(PageNumberPagination):
    """A bounded, client-selectable page size shared by all resource lists."""

    page_size = DEFAULT_PAGE_SIZE
    page_size_query_param = "page_size"
    max_page_size = MAX_PAGE_SIZE

    def get_paginated_response(self, data: list) -> Response:
        response = super().get_paginated_response(data)
        response.data.update(
            page_size=self.page.paginator.per_page, total_pages=self.page.paginator.num_pages
        )
        return response

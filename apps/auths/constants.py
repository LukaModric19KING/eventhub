from datetime import timedelta

from django.utils.translation import gettext_lazy as _

ACCESS_LIFETIME = timedelta(minutes=15)
REFRESH_LIFETIME = timedelta(days=1)
ACCESS_HEADER = "X-Access-Token"
REFRESH_HEADER = "X-Refresh-Token"
INVALID_LOGIN = _("Invalid email or password.")

"""Cache-based throttle for the public inquiry intake endpoint.

The default Django cache (LocMemCache unless configured otherwise) is
per-process. Behind multiple workers this is a soft limit; deploy an edge
limit such as Nginx ``limit_req`` or a shared cache for a hard guarantee.
"""
import hashlib
import logging
import time

from django.conf import settings
from django.core.cache import cache
from rest_framework.throttling import BaseThrottle

logger = logging.getLogger(__name__)


class PublicInquiryThrottle(BaseThrottle):
    cache_prefix = "public_inquiry_throttle"

    def __init__(self):
        self.wait_seconds = 0

    def get_client_ip(self, request):
        if getattr(settings, "PUBLIC_INQUIRY_TRUST_XFF", False):
            forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
            if forwarded:
                first = forwarded.split(",")[0].strip()
                if first:
                    return first
        return request.META.get("REMOTE_ADDR", "") or "unknown"

    def allow_request(self, request, view):
        limit = int(getattr(settings, "PUBLIC_INQUIRY_THROTTLE_COUNT", 5))
        window = int(getattr(settings, "PUBLIC_INQUIRY_THROTTLE_WINDOW_SECONDS", 3600))
        if limit <= 0 or window <= 0:
            return True

        now = int(time.time())
        window_id = now // window
        ip_hash = hashlib.sha256(
            self.get_client_ip(request).encode("utf-8")
        ).hexdigest()[:24]
        key = f"{self.cache_prefix}:{ip_hash}:{window_id}"

        try:
            if not cache.add(key, 0, timeout=window * 2):
                pass
            try:
                current = cache.incr(key)
            except ValueError:
                cache.set(key, 1, timeout=window * 2)
                current = 1
        except Exception:
            # Availability over strictness if the cache backend is down.
            logger.exception("Public inquiry throttle cache unavailable")
            return True

        if current > limit:
            self.wait_seconds = max(1, window - (now % window))
            return False
        return True

    def wait(self):
        return self.wait_seconds

from core.request_context import set_current_request, clear_current_request


class AuditRequestMiddleware:
    """Django request را در thread-local ذخیره می‌کند تا signals به آن دسترسی داشته باشند"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        set_current_request(request)
        try:
            response = self.get_response(request)
        finally:
            clear_current_request()
        return response
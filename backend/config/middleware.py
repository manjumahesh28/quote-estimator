class VercelPathMiddleware:
    """Vercel passes the original path as ?__path=...; restore it for URL matching."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        original = request.GET.get("__path")
        if original is not None:
            request.path_info = "/" + original.lstrip("/")
        return self.get_response(request)
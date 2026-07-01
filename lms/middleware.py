import threading
from django.utils.deprecation import MiddlewareMixin

# Thread-local storage to hold the tenant_id for the duration of the request
_thread_locals = threading.local()


def get_current_tenant():
    """Retrieve the current tenant ID from thread-local storage."""
    return getattr(_thread_locals, 'tenant_id', None)


def set_current_tenant(tenant_id):
    """Set the current tenant ID in thread-local storage."""
    _thread_locals.tenant_id = tenant_id


class TenantMiddleware(MiddlewareMixin):
    """
    Middleware that extracts the 'X-Tenant-ID' header from the incoming request
    and stores it in thread-local storage so that query filtering can be applied.
    """
    def process_request(self, request):
        tenant_id = request.headers.get('X-Tenant-ID') or request.META.get('HTTP_X_TENANT_ID')
        if tenant_id:
            set_current_tenant(tenant_id)
        else:
            set_current_tenant(None)

    def process_response(self, request, response):
        # Clear the thread-local storage on response completion to avoid leaks
        set_current_tenant(None)
        return response

from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    # IAM Auth Mock endpoints using simplejwt
    path('api/iam/v1/auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/iam/v1/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    # LMS endpoints
    path('api/lms/v1/', include('lms.urls')),
    
    # OpenAPI Schema & Docs endpoints
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/schema/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

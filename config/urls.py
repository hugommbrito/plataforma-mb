from django.contrib import admin
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from core.spa import spa

urlpatterns = [
    path('admin/', admin.site.urls),
    path('documentos/', include('documentos.urls')),
    path('api/v1/', include(('config.api', 'api'))),
    # Schema OpenAPI e documentação navegável: só superusuário (SPECTACULAR_SETTINGS.SERVE_PERMISSIONS).
    path('api/schema/', SpectacularAPIView.as_view(), name='api-schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='api-schema'), name='api-docs'),
    # Qualquer outra rota é da SPA. Prefixos do backend ficam de fora para que, ex., /api/x
    # inexistente responda 404 em vez do index.html, e /admin continue redirecionando para /admin/.
    re_path(r'^(?!(?:api|admin|documentos|static|media)(?:/|$)).*$', spa, name='spa'),
]

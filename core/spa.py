from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET


@require_GET
@never_cache  # o index.html aponta para os assets com hash do build atual; nunca pode ficar em cache
def spa(request):
    """Devolve o index.html da SPA para qualquer rota que não seja da API, do admin ou de estáticos.
    O roteamento de verdade acontece no navegador (TanStack Router)."""
    index = settings.FRONTEND_DIST / 'index.html'
    if not index.is_file():
        return HttpResponse(
            'Interface não compilada. Em desenvolvimento, use o Vite (cd frontend && npm run dev) '
            'em http://localhost:5173; o admin continua em /admin/.',
            status=404, content_type='text/plain; charset=utf-8',
        )
    return FileResponse(index.open('rb'), content_type='text/html; charset=utf-8')

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.contenttypes.models import ContentType
from django.http import JsonResponse

from .admin import TIPOS_POR_ENTIDADE
from .models import Documento
from .utils import modelos_documentaveis

T = Documento.Tipo


@staff_member_required
def ajax_objetos(request):
    """Retorna objetos e tipos permitidos para o ContentType recebido.

    Só atende entidades documentáveis e exige permissão de visualização do model. Sem essas
    checagens, qualquer usuário staff listaria qualquer tabela pelo id do ContentType
    (inclusive usuários e sessões, cujo __str__ é a própria chave da sessão).
    """
    vazio = JsonResponse({'objetos': [], 'tipos': []})
    try:
        ct = ContentType.objects.get(pk=request.GET.get('ct'))
    except (ContentType.DoesNotExist, ValueError, TypeError):
        return vazio

    model = ct.model_class()
    if model not in modelos_documentaveis():
        return vazio
    if not request.user.has_perm(f'{ct.app_label}.view_{ct.model}'):
        return vazio

    objetos = [{'id': obj.pk, 'texto': str(obj)} for obj in model.objects.all()]
    tipos_permitidos = TIPOS_POR_ENTIDADE.get(ct.model, [])
    tipos = [{'valor': v, 'label': l} for v, l in T.choices if v in tipos_permitidos]

    return JsonResponse({'objetos': objetos, 'tipos': tipos})

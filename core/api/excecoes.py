from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError, RestrictedError
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

LIMITE_VINCULADOS = 20


def tratar_excecao(exc, context):
    """Exception handler da API.

    - ProtectedError/RestrictedError (on_delete=PROTECT) → 409 com o que impede a exclusão.
    - ValidationError do Django (model.full_clean() fora de um serializer) → 400 no formato do DRF.
    - Sem sessão → 401 (o DRF responderia 403 com autenticação por sessão). Assim a SPA distingue
      "sessão expirada, volte ao login" de "sem permissão para isto".
    """
    if isinstance(exc, (ProtectedError, RestrictedError)):
        objetos = exc.protected_objects if isinstance(exc, ProtectedError) else exc.restricted_objects
        vinculados = [str(obj) for obj in list(objetos)[:LIMITE_VINCULADOS]]
        return Response(
            {'detail': 'Não é possível excluir: há registros vinculados.', 'vinculados': vinculados},
            status=status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, DjangoValidationError):
        detalhe = exc.message_dict if hasattr(exc, 'error_dict') else {'non_field_errors': exc.messages}
        exc = ValidationError(detalhe)
    resposta = exception_handler(exc, context)
    if resposta is not None and isinstance(exc, NotAuthenticated):
        resposta.status_code = status.HTTP_401_UNAUTHORIZED
    return resposta

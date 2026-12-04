from rest_framework.permissions import SAFE_METHODS, BasePermission, DjangoModelPermissions

from core.papeis import papel_de, pode_editar


class PapelPermission(DjangoModelPermissions):
    """Permissão padrão da API.

    - Exige um papel (Gestor, Leitor ou superusuário); usuário autenticado sem papel recebe 403.
    - Views de model (GenericAPIView/ViewSet): permissões do model, inclusive view_* no GET,
      que o DjangoModelPermissions original não exige.
    - Views sem model (APIView): leitura para qualquer papel; escrita só para quem pode editar.
    """

    perms_map = {
        **DjangoModelPermissions.perms_map,
        'GET': ['%(app_label)s.view_%(model_name)s'],
        'HEAD': ['%(app_label)s.view_%(model_name)s'],
    }

    def has_permission(self, request, view):
        if papel_de(request.user) is None:
            return False
        if not hasattr(view, 'get_queryset'):
            return request.method in SAFE_METHODS or pode_editar(request.user)
        return super().has_permission(request, view)


class TemPermissao(BasePermission):
    """Exige uma permissão específica do Django, além do papel. Uso: TemPermissao.de('core.view_x')."""

    permissao = None

    @classmethod
    def de(cls, permissao):
        return type(f'TemPermissao_{permissao}', (cls,), {'permissao': permissao})

    def has_permission(self, request, view):
        return papel_de(request.user) is not None and request.user.has_perm(self.permissao)


class TemPapel(BasePermission):
    """Qualquer papel, em qualquer método. Para ações sobre a própria conta (senha, logout)."""

    def has_permission(self, request, view):
        return papel_de(request.user) is not None


class SomenteSuperusuario(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_superuser)

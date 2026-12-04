"""Papéis de acesso à interface: Gestor (edita tudo) e Leitor (consulta, relatórios e exportação).

Cada papel é um Group do Django com as permissões definidas aqui, em código. sincronizar_papeis()
roda após cada migrate (ver CoreConfig.ready) e reaplica o conjunto exato, de modo que models
novos dos apps de domínio entram nos papéis sem passo manual. Alterações feitas à mão nesses
grupos pelo /admin são desfeitas no próximo deploy.
"""

GESTOR = 'Gestor'
LEITOR = 'Leitor'

# Apps cujos models todos os papéis enxergam (Gestor também edita).
APPS_DE_DOMINIO = ['pessoas', 'imoveis', 'contratos', 'documentos']

# Permissões extras, fora dos apps de domínio, por papel.
EXTRAS = {
    GESTOR: ['core.view_registroacesso'],
    LEITOR: [],
}


def sincronizar_papeis(**kwargs):
    from django.contrib.auth.models import Group, Permission

    dominio = Permission.objects.filter(content_type__app_label__in=APPS_DE_DOMINIO)
    for nome, base in ((GESTOR, dominio), (LEITOR, dominio.filter(codename__startswith='view_'))):
        extras = [
            Permission.objects.get(content_type__app_label=app_label, codename=codename)
            for app_label, codename in (perm.split('.') for perm in EXTRAS[nome])
        ]
        grupo, _ = Group.objects.get_or_create(name=nome)
        grupo.permissions.set([*base, *extras])


def _nomes_dos_grupos(user):
    # Cacheado no objeto user, que vive só durante o request.
    if not hasattr(user, '_papeis_cache'):
        user._papeis_cache = set(user.groups.values_list('name', flat=True))
    return user._papeis_cache


def papel_de(user):
    """'Superusuário', 'Gestor', 'Leitor' ou None (usuário sem acesso à interface)."""
    if not user or not user.is_authenticated or not user.is_active:
        return None
    if user.is_superuser:
        return 'Superusuário'
    grupos = _nomes_dos_grupos(user)
    if GESTOR in grupos:
        return GESTOR
    if LEITOR in grupos:
        return LEITOR
    return None


def pode_editar(user):
    return papel_de(user) in ('Superusuário', GESTOR)

import ipaddress

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class RegistroAcesso(models.Model):
    """Quem acessou o quê e quando: logins, fichas abertas, downloads e exportações.

    Gravado pela API via registrar_acesso(); só leitura na interface (Gestor e superusuário).
    """

    class Acao(models.TextChoices):
        LOGIN = 'LOGIN', 'Login'
        LOGIN_FALHOU = 'LOGIN_FALHOU', 'Login recusado'
        LOGOUT = 'LOGOUT', 'Logout'
        VISUALIZACAO = 'VISUALIZACAO', 'Visualização'
        DOWNLOAD = 'DOWNLOAD', 'Download'
        EXPORTACAO = 'EXPORTACAO', 'Exportação'

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name='acessos', verbose_name='usuário',
    )
    acao = models.CharField('ação', max_length=20, choices=Acao.choices)
    # Alvo opcional (ficha aberta, documento baixado). alvo_repr guarda o nome no momento do acesso,
    # para o registro continuar legível mesmo que o alvo seja renomeado ou excluído.
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    alvo = GenericForeignKey('content_type', 'object_id')
    alvo_repr = models.CharField('alvo', max_length=200, blank=True)
    detalhe = models.CharField(max_length=300, blank=True)
    ip = models.GenericIPAddressField('IP', null=True, blank=True)
    momento = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'registro de acesso'
        verbose_name_plural = 'registros de acesso'
        ordering = ['-momento']
        indexes = [models.Index(fields=['content_type', 'object_id'])]

    def __str__(self):
        quem = self.usuario or 'anônimo'
        return f'{self.momento:%d/%m/%Y %H:%M} — {quem} — {self.get_acao_display()}'


def ip_do_request(request):
    """IP do cliente, ou None se não for um IP válido.

    Atrás do proxy do Railway, usa o último item de X-Forwarded-For (acrescentado pelo próprio proxy);
    os anteriores vêm do cliente e podem ser forjados.
    """
    encaminhado = request.META.get('HTTP_X_FORWARDED_FOR', '')
    candidato = encaminhado.split(',')[-1].strip() if encaminhado else request.META.get('REMOTE_ADDR', '')
    try:
        return str(ipaddress.ip_address(candidato))
    except ValueError:
        return None


def registrar_acesso(request, acao, alvo=None, detalhe='', usuario=None):
    """Grava um RegistroAcesso. `usuario` só precisa ser informado quando difere de request.user
    (ex.: logout, em que a sessão já foi encerrada, ou tentativa de login sem usuário autenticado)."""
    if usuario is None and request.user.is_authenticated:
        usuario = request.user
    return RegistroAcesso.objects.create(
        usuario=usuario,
        acao=acao,
        content_type=ContentType.objects.get_for_model(alvo) if alvo is not None else None,
        object_id=alvo.pk if alvo is not None else None,
        alvo_repr=str(alvo)[:200] if alvo is not None else '',
        detalhe=detalhe[:300],
        ip=ip_do_request(request),
    )

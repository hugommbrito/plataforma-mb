import django_filters
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import RegistroAcesso, registrar_acesso

from .paginacao import Paginacao
from .permissions import TemPapel


class RegistroAcessoSerializer(serializers.ModelSerializer):
    usuario = serializers.SerializerMethodField()
    acao_label = serializers.CharField(source='get_acao_display')

    class Meta:
        model = RegistroAcesso
        fields = ['id', 'momento', 'usuario', 'acao', 'acao_label', 'alvo_repr', 'detalhe', 'ip']

    def get_usuario(self, obj) -> str | None:
        return obj.usuario.get_username() if obj.usuario else None


class RegistroAcessoFiltro(django_filters.FilterSet):
    de = django_filters.DateFilter(field_name='momento', lookup_expr='date__gte')
    ate = django_filters.DateFilter(field_name='momento', lookup_expr='date__lte')
    usuario = django_filters.CharFilter(field_name='usuario__username')

    class Meta:
        model = RegistroAcesso
        fields = ['acao', 'usuario', 'de', 'ate']


class RegistroAcessoListView(generics.ListAPIView):
    """Registro de acessos. Exige core.view_registroacesso (Gestor e superusuário)."""

    queryset = RegistroAcesso.objects.select_related('usuario')
    serializer_class = RegistroAcessoSerializer
    pagination_class = Paginacao
    filterset_class = RegistroAcessoFiltro


class ExportacaoSerializer(serializers.Serializer):
    tela = serializers.CharField(max_length=100)
    linhas = serializers.IntegerField(min_value=0)


class ExportacaoView(APIView):
    """A exportação .xlsx é gerada no navegador; a SPA avisa aqui para ficar no registro de acessos."""

    permission_classes = [TemPapel]

    @extend_schema(request=ExportacaoSerializer, responses={204: None})
    def post(self, request):
        dados = ExportacaoSerializer(data=request.data)
        dados.is_valid(raise_exception=True)
        tela, linhas = dados.validated_data['tela'], dados.validated_data['linhas']
        registrar_acesso(request, RegistroAcesso.Acao.EXPORTACAO, detalhe=f'{tela} ({linhas} linhas)')
        return Response(status=status.HTTP_204_NO_CONTENT)

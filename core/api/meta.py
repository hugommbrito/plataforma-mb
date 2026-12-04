from django.contrib.contenttypes.models import ContentType
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from contratos.models import Contrato, Garantia
from documentos.models import TIPOS_POR_ENTIDADE, Documento
from documentos.utils import modelos_documentaveis
from imoveis.models import Imovel
from imoveis.widgets import ESTADOS_BR
from pessoas.models import Pessoa


def _opcoes(choices):
    return [{'valor': valor, 'label': label} for valor, label in choices.choices]


def _schema(schema):
    # As chaves são membros de TextChoices; no JSON vão como o código ('AP', 'MA').
    return {str(tipo.value if hasattr(tipo, 'value') else tipo): campos for tipo, campos in schema.items()}


class OpcaoSerializer(serializers.Serializer):
    valor = serializers.CharField()
    label = serializers.CharField()


class CampoSchemaSerializer(serializers.Serializer):
    campo = serializers.CharField()
    label = serializers.CharField()
    tipo = serializers.ChoiceField(choices=['texto', 'numero', 'decimal', 'data', 'booleano'])
    obrigatorio = serializers.BooleanField()


class EnumsSerializer(serializers.Serializer):
    pessoa_tipo = OpcaoSerializer(many=True)
    imovel_tipo = OpcaoSerializer(many=True)
    imovel_status = OpcaoSerializer(many=True)
    contrato_indice = OpcaoSerializer(many=True)
    garantia_tipo = OpcaoSerializer(many=True)
    documento_tipo = OpcaoSerializer(many=True)


class EntidadeDocumentavelSerializer(serializers.Serializer):
    chave = serializers.CharField()
    label = serializers.CharField()
    content_type_id = serializers.IntegerField()


class MetaSerializer(serializers.Serializer):
    enums = EnumsSerializer()
    caracteristicas_schema = serializers.DictField(child=CampoSchemaSerializer(many=True))
    metadados_schema = serializers.DictField(child=CampoSchemaSerializer(many=True))
    tipos_por_entidade = serializers.DictField(child=serializers.ListField(child=serializers.CharField()))
    entidades_documentaveis = EntidadeDocumentavelSerializer(many=True)
    ufs = serializers.ListField(child=serializers.CharField())


class MetaView(APIView):
    """Tudo o que a SPA precisa para montar selects e formulários dinâmicos, numa chamada só.

    Muda apenas com deploy, então a SPA guarda em cache pela sessão inteira.
    """

    @extend_schema(responses={200: MetaSerializer})
    def get(self, request):
        return Response(MetaSerializer({
            'enums': {
                'pessoa_tipo': _opcoes(Pessoa.Tipo),
                'imovel_tipo': _opcoes(Imovel.Tipo),
                'imovel_status': _opcoes(Imovel.Status),
                'contrato_indice': _opcoes(Contrato.Indice),
                'garantia_tipo': _opcoes(Garantia.Tipo),
                'documento_tipo': _opcoes(Documento.Tipo),
            },
            'caracteristicas_schema': _schema(Imovel.CARACTERISTICAS_SCHEMA),
            'metadados_schema': _schema(Documento.METADADOS_SCHEMA),
            'tipos_por_entidade': {
                entidade: [str(t.value) for t in tipos] for entidade, tipos in TIPOS_POR_ENTIDADE.items()
            },
            'entidades_documentaveis': [
                {
                    'chave': model._meta.model_name,
                    'label': str(model._meta.verbose_name),
                    'content_type_id': ContentType.objects.get_for_model(model).pk,
                }
                for model in modelos_documentaveis()
            ],
            'ufs': ESTADOS_BR,
        }).data)


class MunicipiosView(APIView):
    """Municípios já usados nos imóveis, agrupados por UF (sugestões do campo município)."""

    @extend_schema(
        parameters=[OpenApiParameter('uf', str, description='Filtra por UF (ex.: PB)')],
        responses={200: {'type': 'object', 'additionalProperties': {'type': 'array', 'items': {'type': 'string'}}}},
    )
    def get(self, request):
        pares = (
            Imovel.objects.exclude(municipio='').exclude(estado='')
            .values_list('estado', 'municipio').distinct().order_by('estado', 'municipio')
        )
        uf = request.query_params.get('uf', '').upper()
        if uf:
            pares = pares.filter(estado=uf)
        agrupados = {}
        for estado, municipio in pares:
            agrupados.setdefault(estado, []).append(municipio)
        return Response(agrupados)

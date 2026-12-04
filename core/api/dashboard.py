from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from contratos.models import Contrato
from documentos.models import Documento
from imoveis.models import Imovel

DIAS_CONTRATOS = 60
DIAS_DOCUMENTOS = 30
STATUS_VIGENTES = ('Ativo', 'Renovado')
# Fora do patrimônio (Vendido) e fora da conta de ocupação (Vendido, Inativo).
FORA_DO_PATRIMONIO = [Imovel.Status.VENDIDO]
FORA_DA_OCUPACAO = [Imovel.Status.VENDIDO, Imovel.Status.INATIVO]

CAMPOS_DO_CADASTRO = [
    ('area', 'Área'),
    ('endereco', 'Endereço'),
    ('titular_registro_id', 'Titular do registro'),
    ('valor_mercado', 'Valor de mercado'),
]


class KpisSerializer(serializers.Serializer):
    total_imoveis = serializers.IntegerField()
    imoveis_locaveis = serializers.IntegerField()
    imoveis_alugados = serializers.IntegerField()
    ocupacao = serializers.DecimalField(max_digits=5, decimal_places=4, help_text='0–1, sobre os locáveis')
    valor_mercado_total = serializers.DecimalField(max_digits=16, decimal_places=2)
    valor_interno_total = serializers.DecimalField(max_digits=16, decimal_places=2)
    contratos_vigentes = serializers.IntegerField()
    aluguel_mensal_contratado = serializers.DecimalField(max_digits=14, decimal_places=2)


class PorStatusSerializer(serializers.Serializer):
    status = serializers.CharField()
    total = serializers.IntegerField()


class PorUfSerializer(serializers.Serializer):
    uf = serializers.CharField()
    total = serializers.IntegerField()
    valor_mercado = serializers.DecimalField(max_digits=16, decimal_places=2)


class ContratoVencendoSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    imovel = serializers.CharField()
    cliente = serializers.CharField()
    data_fim = serializers.DateField()
    dias = serializers.IntegerField()


class DocumentoVencendoSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    tipo = serializers.CharField()
    descricao = serializers.CharField(allow_blank=True)
    vinculado_a = serializers.CharField()
    vencimento = serializers.DateField()
    dias = serializers.IntegerField(help_text='Negativo = vencido')


class CadastroIncompletoSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nome = serializers.CharField()
    faltando = serializers.ListField(child=serializers.CharField())


class DashboardSerializer(serializers.Serializer):
    hoje = serializers.DateField()
    kpis = KpisSerializer()
    por_status = PorStatusSerializer(many=True)
    por_uf = PorUfSerializer(many=True)
    contratos_vencendo = ContratoVencendoSerializer(many=True)
    documentos_vencendo = DocumentoVencendoSerializer(many=True)
    cadastro_incompleto = CadastroIncompletoSerializer(many=True)


class DashboardView(APIView):
    @extend_schema(responses={200: DashboardSerializer})
    def get(self, request):
        hoje = timezone.localdate()
        imoveis = list(Imovel.objects.prefetch_related('imovelproprietario_set__proprietario'))
        no_patrimonio = [i for i in imoveis if i.status not in FORA_DO_PATRIMONIO]
        locaveis = [i for i in imoveis if i.status not in FORA_DA_OCUPACAO]
        alugados = [i for i in locaveis if i.status == Imovel.Status.ALUGADO]

        contratos = Contrato.objects.filter(rescindido_em__isnull=True).select_related('imovel', 'cliente__pessoa')
        vigentes = [c for c in contratos if c.status in STATUS_VIGENTES]

        return Response(DashboardSerializer({
            'hoje': hoje,
            'kpis': {
                'total_imoveis': len(no_patrimonio),
                'imoveis_locaveis': len(locaveis),
                'imoveis_alugados': len(alugados),
                'ocupacao': round(Decimal(len(alugados)) / len(locaveis), 4) if locaveis else Decimal('0'),
                'valor_mercado_total': sum((i.valor_mercado or 0 for i in no_patrimonio), Decimal('0')),
                'valor_interno_total': sum((i.valor_interno or 0 for i in no_patrimonio), Decimal('0')),
                'contratos_vigentes': len(vigentes),
                'aluguel_mensal_contratado': sum((c.valor_aluguel for c in vigentes), Decimal('0')),
            },
            'por_status': list(
                Imovel.objects.values('status').annotate(total=Count('id')).order_by('-total', 'status')
            ),
            'por_uf': [
                {'uf': linha['estado'], 'total': linha['total'], 'valor_mercado': linha['valor'] or Decimal('0')}
                for linha in Imovel.objects.exclude(status__in=FORA_DO_PATRIMONIO).exclude(estado='')
                .values('estado').annotate(total=Count('id'), valor=Sum('valor_mercado')).order_by('-total', 'estado')
            ],
            'contratos_vencendo': self._contratos_vencendo(vigentes, hoje),
            'documentos_vencendo': self._documentos_vencendo(hoje),
            'cadastro_incompleto': self._cadastro_incompleto(no_patrimonio),
        }).data)

    def _contratos_vencendo(self, vigentes, hoje):
        limite = hoje + timedelta(days=DIAS_CONTRATOS)
        vencendo = sorted((c for c in vigentes if c.data_fim <= limite), key=lambda c: c.data_fim)
        return [
            {
                'id': c.pk, 'imovel': c.imovel.nome, 'cliente': str(c.cliente.pessoa),
                'data_fim': c.data_fim, 'dias': (c.data_fim - hoje).days,
            }
            for c in vencendo
        ]

    def _documentos_vencendo(self, hoje):
        """Vencidos há até 30 dias e a vencer nos próximos 30. Vencimentos mais antigos costumam ser
        de documentos já substituídos por versões novas, então ficam de fora."""
        rotulos = dict(Documento.Tipo.choices)
        documentos = (
            Documento.objects
            .filter(vencimento__range=(hoje - timedelta(days=DIAS_DOCUMENTOS), hoje + timedelta(days=DIAS_DOCUMENTOS)))
            .order_by('vencimento')
            .prefetch_related('content_object')
        )
        return [
            {
                'id': d.pk, 'tipo': rotulos.get(d.tipo, d.tipo), 'descricao': d.descricao,
                'vinculado_a': str(d.content_object) if d.content_object else 'sem vínculo',
                'vencimento': d.vencimento, 'dias': (d.vencimento - hoje).days,
            }
            for d in documentos
        ]

    def _cadastro_incompleto(self, imoveis):
        resultado = []
        for imovel in imoveis:
            faltando = [rotulo for campo, rotulo in CAMPOS_DO_CADASTRO if not getattr(imovel, campo)]
            if faltando:
                resultado.append({'id': imovel.pk, 'nome': imovel.nome, 'faltando': faltando})
        return resultado

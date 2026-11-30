from datetime import date, datetime, timedelta
from datetime import timezone as dt_timezone
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from config.utils import add_months
from contratos.models import Contrato, Garantia
from imoveis.models import Imovel
from pessoas.models import PerfilCliente, PerfilFiador, Pessoa


def _contrato(**campos):
    """Contrato em memória (sem FKs): basta para data_fim, status e clean()."""
    padrao = {'data_inicio': date(2024, 1, 10), 'vigencia': 12, 'valor_aluguel': Decimal('1000'), 'dia_vencimento': 10}
    return Contrato(**{**padrao, **campos})


class DataFimTests(SimpleTestCase):
    def test_sem_renovacao(self):
        self.assertEqual(_contrato().data_fim, date(2025, 1, 10))

    def test_soma_as_renovacoes_automaticas(self):
        contrato = _contrato(renovacao_automatica=True, quant_renov_automaticas=2)
        self.assertEqual(contrato.data_fim, date(2027, 1, 10))

    def test_ignora_quantidade_quando_renovacao_desligada(self):
        contrato = _contrato(renovacao_automatica=False, quant_renov_automaticas=2)
        self.assertEqual(contrato.data_fim, date(2025, 1, 10))

    def test_ajusta_para_o_ultimo_dia_do_mes(self):
        self.assertEqual(_contrato(data_inicio=date(2025, 1, 31), vigencia=1).data_fim, date(2025, 2, 28))

    def test_sem_vigencia(self):
        self.assertIsNone(_contrato(vigencia=None).data_fim)


class StatusTests(SimpleTestCase):
    """Datas relativas a hoje (America/Sao_Paulo), para não depender de quando o teste roda."""

    def setUp(self):
        self.hoje = timezone.localdate()

    def test_futuro(self):
        self.assertEqual(_contrato(data_inicio=self.hoje + timedelta(days=1)).status, 'Futuro')

    def test_ativo(self):
        self.assertEqual(_contrato(data_inicio=self.hoje).status, 'Ativo')

    def test_ultimo_dia_da_vigencia_ainda_e_ativo(self):
        try:
            inicio = self.hoje.replace(year=self.hoje.year - 1)
        except ValueError:  # 29/fev
            self.skipTest('Sem data equivalente no ano anterior.')
        self.assertEqual(_contrato(data_inicio=inicio).status, 'Ativo')

    def test_renovado(self):
        contrato = _contrato(
            data_inicio=add_months(self.hoje, -13), renovacao_automatica=True, quant_renov_automaticas=1,
        )
        self.assertEqual(contrato.status, 'Renovado')

    def test_vencido(self):
        self.assertEqual(_contrato(data_inicio=add_months(self.hoje, -13)).status, 'Vencido')

    def test_renovacao_sem_quantidade_vence_no_primeiro_termo(self):
        contrato = _contrato(data_inicio=add_months(self.hoje, -13), renovacao_automatica=True)
        self.assertEqual(contrato.status, 'Vencido')

    def test_rescindido(self):
        contrato = _contrato(data_inicio=add_months(self.hoje, -3), rescindido_em=self.hoje - timedelta(days=1))
        self.assertEqual(contrato.status, 'Rescindido')

    def test_dados_incompletos(self):
        self.assertEqual(_contrato(vigencia=None).status, '—')


class ContratoCleanTests(SimpleTestCase):
    def _erros(self, contrato):
        with self.assertRaises(ValidationError) as ctx:
            contrato.clean()
        return ctx.exception.message_dict

    def test_vigencia_precisa_ser_positiva(self):
        self.assertIn('vigencia', self._erros(_contrato(vigencia=0)))

    def test_dia_de_vencimento_zero_e_rejeitado(self):
        self.assertIn('dia_vencimento', self._erros(_contrato(dia_vencimento=0)))

    def test_dia_de_vencimento_acima_de_28_e_rejeitado(self):
        self.assertIn('dia_vencimento', self._erros(_contrato(dia_vencimento=29)))

    def test_dias_limite_sao_aceitos(self):
        _contrato(dia_vencimento=1).clean()
        _contrato(dia_vencimento=28).clean()

    def test_rescisao_antes_do_inicio_e_rejeitada(self):
        contrato = _contrato(rescindido_em=date(2024, 1, 9))
        self.assertIn('rescindido_em', self._erros(contrato))


class ComBancoMixin:
    def setUp(self):
        self.imovel = Imovel.objects.create(nome='Apto Centro', tipo='AP', estado='PB', municipio='João Pessoa')
        self.cliente = PerfilCliente.objects.create(pessoa=Pessoa.objects.create(nome='Maria Oliveira'))


class HistoricoPrecosTests(ComBancoMixin, TestCase):
    def _criar(self):
        return Contrato.objects.create(
            imovel=self.imovel, cliente=self.cliente, data_inicio=date(2024, 1, 10),
            vigencia=12, valor_aluguel=Decimal('1000'), dia_vencimento=10,
        )

    def test_um_periodo_sem_alteracao_de_valor(self):
        contrato = self._criar()
        contrato.observacoes = 'outra alteração, mesmo valor'
        contrato.save()
        self.assertEqual(
            contrato.historico_precos,
            [{'valor': Decimal('1000.00'), 'inicio': date(2024, 1, 10), 'fim': None}],
        )

    def test_mudanca_de_valor_abre_novo_periodo(self):
        contrato = self._criar()
        contrato.valor_aluguel = Decimal('1100')
        contrato.save()
        hoje = timezone.localdate()
        self.assertEqual(contrato.historico_precos, [
            {'valor': Decimal('1000.00'), 'inicio': date(2024, 1, 10), 'fim': hoje},
            {'valor': Decimal('1100.00'), 'inicio': hoje, 'fim': None},
        ])

    def test_data_da_mudanca_usa_o_fuso_local(self):
        """Edição às 23:30 de Brasília é 02:30 UTC do dia seguinte; o período deve virar no dia local."""
        contrato = self._criar()
        contrato.valor_aluguel = Decimal('1100')
        contrato.save()
        criacao, edicao = contrato.history.order_by('history_date')
        Historico = type(edicao)
        Historico.objects.filter(pk=criacao.pk).update(history_date=datetime(2026, 3, 1, 12, 0, tzinfo=dt_timezone.utc))
        Historico.objects.filter(pk=edicao.pk).update(history_date=datetime(2026, 3, 11, 2, 30, tzinfo=dt_timezone.utc))
        periodos = contrato.historico_precos
        self.assertEqual(periodos[0]['fim'], date(2026, 3, 10))
        self.assertEqual(periodos[1]['inicio'], date(2026, 3, 10))


class GarantiaCleanTests(ComBancoMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.contrato = Contrato.objects.create(
            imovel=self.imovel, cliente=self.cliente, data_inicio=date(2024, 1, 10),
            vigencia=12, valor_aluguel=Decimal('1000'), dia_vencimento=10,
        )
        self.fiador = PerfilFiador.objects.create(pessoa=Pessoa.objects.create(nome='João Fiador'))

    def test_fiador_obrigatorio_no_tipo_fiador(self):
        with self.assertRaises(ValidationError):
            Garantia(contrato=self.contrato, tipo=Garantia.Tipo.FIADOR).clean()
        Garantia(contrato=self.contrato, tipo=Garantia.Tipo.FIADOR, fiador=self.fiador).clean()

    def test_fiador_proibido_nos_outros_tipos(self):
        with self.assertRaises(ValidationError):
            Garantia(contrato=self.contrato, tipo=Garantia.Tipo.SEGURO, fiador=self.fiador).clean()
        Garantia(contrato=self.contrato, tipo=Garantia.Tipo.SEGURO).clean()

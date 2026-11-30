from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from imoveis.models import Imovel, ImovelProprietario
from pessoas.models import PerfilProprietario, Pessoa


def _proprietario(nome, interno):
    return PerfilProprietario.objects.create(pessoa=Pessoa.objects.create(nome=nome), interno=interno)


def _imovel(nome='Apto Centro', **campos):
    return Imovel.objects.create(nome=nome, tipo='AP', estado='PB', municipio='João Pessoa', **campos)


class CalculadosTests(TestCase):
    def setUp(self):
        self.familia = _proprietario('Família', interno=True)
        self.terceiro = _proprietario('Terceiro', interno=False)
        self.imovel = _imovel(valor_mercado=Decimal('1000000'), area=Decimal('100'))
        ImovelProprietario.objects.create(imovel=self.imovel, proprietario=self.familia, participacao=Decimal('0.6'))
        ImovelProprietario.objects.create(imovel=self.imovel, proprietario=self.terceiro, participacao=Decimal('0.4'))

    def test_participacao_interna_soma_so_internos(self):
        self.assertEqual(self.imovel.participacao_interna_pct, Decimal('0.6'))

    def test_participacao_sem_proprietarios_e_decimal_zero(self):
        valor = _imovel('Sem dono').participacao_interna_pct
        self.assertEqual(valor, Decimal('0'))
        self.assertIsInstance(valor, Decimal)

    def test_valor_interno(self):
        self.assertEqual(self.imovel.valor_interno, Decimal('600000.00'))
        self.assertIsNone(_imovel('Sem valor').valor_interno)

    def test_valor_por_m2(self):
        self.assertEqual(self.imovel.valor_por_m2, Decimal('10000.00'))
        self.assertIsNone(_imovel('Sem área', valor_mercado=Decimal('500000')).valor_por_m2)

    def test_registro_regularizado(self):
        self.assertIsNone(self.imovel.registro_regularizado)  # sem titular

        self.imovel.titular_registro = self.familia.pessoa
        self.assertTrue(self.imovel.registro_regularizado)

        self.imovel.titular_registro = Pessoa.objects.create(nome='Outra pessoa')
        self.assertFalse(self.imovel.registro_regularizado)

    def test_listagem_com_prefetch_nao_consulta_por_imovel(self):
        for i in range(3):
            imovel = _imovel(f'Imóvel {i}', valor_mercado=Decimal('100000'), titular_registro=self.familia.pessoa)
            ImovelProprietario.objects.create(imovel=imovel, proprietario=self.familia, participacao=Decimal('1'))

        # 1 consulta de imóveis + 1 de participações + 1 de proprietários, qualquer que seja o total
        with self.assertNumQueries(3):
            imoveis = Imovel.objects.prefetch_related('imovelproprietario_set__proprietario')
            for imovel in imoveis:
                imovel.participacao_interna_pct
                imovel.valor_interno
                imovel.registro_regularizado


class ImovelProprietarioCleanTests(TestCase):
    def setUp(self):
        self.imovel = _imovel()
        self.dono = _proprietario('Dono', interno=True)

    def test_participacao_fora_do_intervalo(self):
        for valor in (Decimal('0'), Decimal('1.5')):
            with self.subTest(valor=valor), self.assertRaises(ValidationError):
                ImovelProprietario(imovel=self.imovel, proprietario=self.dono, participacao=valor).clean()

    def test_soma_acima_de_100_por_cento(self):
        ImovelProprietario.objects.create(imovel=self.imovel, proprietario=self.dono, participacao=Decimal('0.7'))
        outro = _proprietario('Outro', interno=False)
        with self.assertRaises(ValidationError):
            ImovelProprietario(imovel=self.imovel, proprietario=outro, participacao=Decimal('0.4')).clean()
        ImovelProprietario(imovel=self.imovel, proprietario=outro, participacao=Decimal('0.3')).clean()

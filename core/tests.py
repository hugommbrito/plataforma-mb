import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path

import openpyxl

from django.core.management import CommandError, call_command
from django.test import TestCase

from imoveis.models import Imovel, ImovelProprietario
from pessoas.models import PerfilProprietario, Pessoa

CABECALHO = [
    'ID', 'Proprietário', 'Nome', '% de Participação', 'Cidade', 'UF', 'Tipo',
    'Valor de Mercado', 'Situação da Escritura', 'OBSERVAÇÃO',
]


class ImportarPlanilhaTests(TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = Path(pasta.name) / 'planilha.xlsx'

    def _planilha(self, imoveis, contratos=()):
        """Monta um .xlsx no mesmo layout do original: linha 1 livre, cabeçalho na 2, dados a partir da coluna B."""
        wb = openpyxl.Workbook()
        aba = wb.active
        aba.title = 'IMÓVEL'
        aba.append([])
        aba.append([None] + CABECALHO)
        for linha in imoveis:
            aba.append([None] + [linha.get(coluna) for coluna in CABECALHO])
        aba_contratos = wb.create_sheet('CONTRATOS LOCAÇÃO')
        aba_contratos.append([])
        aba_contratos.append([None, 'ID', 'Status', 'Imóvel'])
        for i, (status, imovel) in enumerate(contratos, start=1):
            aba_contratos.append([None, i, status, imovel])
        wb.save(self.caminho)

    def _importar(self, commit=False):
        saida = StringIO()
        call_command('importar_planilha', str(self.caminho), commit=commit, interactive=False, stdout=saida)
        return saida.getvalue()

    def _linhas_padrao(self):
        return [
            {'ID': 1, 'Proprietário': 'MABIC', 'Nome': 'Apto 1', '% de Participação': 1,
             'Cidade': 'CAMPINA GRANDE', 'UF': 'PB', 'Tipo': 'APARTAMENTO',
             'Valor de Mercado': 220000, 'Situação da Escritura': 'PIRES', 'OBSERVAÇÃO': 'Pedir matrícula'},
            {'ID': 2, 'Proprietário': 'G274', 'Nome': 'Galpão 2', '% de Participação': 0.25,
             'Cidade': 'CONDE', 'UF': 'PB', 'Tipo': 'GALPÃO', 'Situação da Escritura': '-'},
            {'ID': 3},                                                    # pré-numerada, em branco
            {'ID': 4, 'Nome': 'RECADO: FALTOU CADASTRAR'},                # sem tipo/UF/cidade
            {'ID': 5, 'Proprietário': 'G274', 'Nome': 'Terreno 5', 'Cidade': 'AQUIRAZ', 'UF': 'CE',
             'Tipo': 'TERRENO', 'Situação da Escritura': 'G274'},         # sem % de participação
        ]

    def test_simulacao_nao_grava_nada(self):
        self._planilha(self._linhas_padrao())

        saida = self._importar()

        self.assertIn('SIMULAÇÃO', saida)
        self.assertEqual(Imovel.objects.count(), 0)
        self.assertEqual(Pessoa.objects.count(), 0)

    def test_commit_grava_imoveis_pessoas_e_vinculos(self):
        self._planilha(self._linhas_padrao(), contratos=[('ATIVO', 'Apto 1'), ('-', 'Galpão 2')])

        self._importar(commit=True)

        apto = Imovel.objects.get(nome='Apto 1')
        self.assertEqual(
            (apto.tipo, apto.estado, apto.municipio, apto.valor_mercado, apto.status, apto.observacoes),
            ('AP', 'PB', 'Campina Grande', Decimal('220000.00'), 'AL', 'Pedir matrícula'),
        )
        self.assertEqual(apto.titular_registro.nome, 'PIRES EMPREENDIMENTOS LTDA')
        self.assertEqual(apto.history.first().history_change_reason, 'Carga planilha Controle Patrimonial')

        galpao = Imovel.objects.get(nome='Galpão 2')
        self.assertEqual((galpao.status, galpao.titular_registro), ('DI', None))
        self.assertEqual(galpao.participacao_interna_pct, Decimal('0.2500'))

        # A linha sem % entra como imóvel, mas sem vínculo de proprietário.
        self.assertFalse(Imovel.objects.get(nome='Terreno 5').imovelproprietario_set.exists())
        # Linha em branco e linha sem tipo/UF/cidade ficam de fora.
        self.assertEqual(Imovel.objects.count(), 3)

        mabic = Pessoa.objects.get(apelido='MABIC')
        self.assertEqual((mabic.nome, mabic.tipo), ('Mattos Brito Empreendimentos e Participações LTDA', 'PJ'))
        self.assertTrue(mabic.perfil_proprietario.interno)
        # PIRES é só titular: vira Pessoa, não ganha perfil de proprietário.
        self.assertEqual(PerfilProprietario.objects.count(), 2)
        self.assertEqual(Pessoa.objects.count(), 3)

    def test_segunda_execucao_nao_cria_nada(self):
        self._planilha(self._linhas_padrao())
        self._importar(commit=True)
        antes = (Pessoa.objects.count(), PerfilProprietario.objects.count(),
                 Imovel.objects.count(), ImovelProprietario.objects.count())

        self._importar(commit=True)

        depois = (Pessoa.objects.count(), PerfilProprietario.objects.count(),
                  Imovel.objects.count(), ImovelProprietario.objects.count())
        self.assertEqual(antes, depois)
        self.assertEqual(Imovel.objects.get(nome='Apto 1').history.count(), 1)

    def test_casa_com_cadastro_existente_e_nao_sobrescreve(self):
        # Mesmo cenário do banco de dev: MABIC já cadastrada pelo nome completo,
        # imóvel já existente com valor diferente do da planilha e sem observações.
        mabic = Pessoa.objects.create(
            nome='Mattos Brito Empreendimentos e Participações LTDA', apelido='MABIC', tipo='PJ'
        )
        perfil = PerfilProprietario.objects.create(pessoa=mabic, interno=True)
        apto = Imovel.objects.create(
            nome='Apto 1', tipo='AP', estado='PB', municipio='Campina Grande', valor_mercado=250000, status='VE'
        )
        ImovelProprietario.objects.create(imovel=apto, proprietario=perfil, participacao=1)
        self._planilha(self._linhas_padrao(), contratos=[('ATIVO', 'Apto 1')])

        saida = self._importar(commit=True)

        apto.refresh_from_db()
        self.assertEqual(apto.valor_mercado, Decimal('250000.00'))   # banco prevalece
        self.assertEqual(apto.status, 'VE')                           # status só na criação
        self.assertEqual(apto.observacoes, 'Pedir matrícula')         # vazio foi preenchido
        self.assertEqual(apto.titular_registro.apelido, 'PIRES')
        self.assertIn('valor_mercado: banco R$ 250.000,00 × planilha R$ 220.000,00', saida)
        self.assertEqual(Imovel.objects.filter(nome='Apto 1').count(), 1)
        self.assertEqual(Pessoa.objects.filter(apelido='MABIC').count(), 1)
        self.assertEqual(apto.imovelproprietario_set.count(), 1)

    def test_erro_em_uma_linha_desfaz_a_carga_inteira(self):
        linhas = self._linhas_padrao()
        linhas.append({'ID': 6, 'Proprietário': 'HB', 'Nome': 'Tipo estranho', '% de Participação': 1,
                       'Cidade': 'CONDE', 'UF': 'PB', 'Tipo': 'CASTELO'})
        self._planilha(linhas)

        with self.assertRaises(CommandError):
            self._importar(commit=True)

        self.assertEqual(Imovel.objects.count(), 0)
        self.assertEqual(Pessoa.objects.count(), 0)

"""
Carga única da planilha "Controle Patrimonial" (aba IMÓVEL): imóveis,
proprietários, participações e titulares de registro. Contratos e clientes
ficam de fora — são cadastrados à mão no admin.

Por padrão apenas SIMULA: executa tudo dentro de uma transação e desfaz no
final. Só grava com --commit. Pode ser reexecutado: casa imóveis pelo nome e
pessoas pelo apelido, e nunca sobrescreve um campo já preenchido no banco.

Uso:
    python manage.py importar_planilha "external docs/Controle Patrimonial.xlsx"
    python manage.py importar_planilha "external docs/Controle Patrimonial.xlsx" --commit

Contra outro banco (ex.: prod), sobrescreva DATABASE_URL só para o comando:
    DATABASE_URL="$(pbpaste)" python manage.py importar_planilha "..."
"""

import os
import warnings
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

import openpyxl

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, connection, transaction

from config.utils import formatar_moeda, formatar_percentual
from imoveis.models import Imovel, ImovelProprietario
from pessoas.models import PerfilProprietario, Pessoa

ABA_IMOVEIS = 'IMÓVEL'
ABA_CONTRATOS = 'CONTRATOS LOCAÇÃO'
LINHA_CABECALHO = 2
MOTIVO_HISTORICO = 'Carga planilha Controle Patrimonial'

COLUNAS_IMOVEL = [
    'ID', 'Proprietário', 'Nome', '% de Participação', 'Cidade', 'UF', 'Tipo',
    'Valor de Mercado', 'Situação da Escritura', 'OBSERVAÇÃO',
]
COLUNAS_OBRIGATORIAS_NA_LINHA = ['Nome', 'Tipo', 'UF', 'Cidade']
# Têm dado na planilha mas não têm campo correspondente no model.
COLUNAS_SEM_DESTINO = ['Custo de Venda Estimado (%)', 'Construtora']

TIPOS = {
    'APARTAMENTO': Imovel.Tipo.APARTAMENTO,
    'TERRENO': Imovel.Tipo.TERRENO,
    'SALA COMERCIAL': Imovel.Tipo.SALA_COMERCIAL,
    'IMÓVEL COMERCIAL': Imovel.Tipo.IMOVEL_COMERCIAL,
    'GALPÃO': Imovel.Tipo.GALPAO,
    'IMÓVEL RESIDENCIAL': Imovel.Tipo.CASA,
}

PF, PJ = Pessoa.Tipo.PF, Pessoa.Tipo.PJ

# Rótulo usado na planilha → como criar a Pessoa quando ela ainda não existe.
# 'nome' só aparece quando o cadastro existente usa um nome diferente do rótulo.
# Só nomes: nenhum CPF/CNPJ fica no código. PF/PJ são estimativas pelo nome.
_ROTULOS = {
    'MABIC': {'nome': 'Mattos Brito Empreendimentos e Participações LTDA', 'tipo': PJ},
    'HB': {'tipo': PJ},
    'MUNDO NOVO': {'tipo': PJ},
    'G045': {'tipo': PJ},
    'G274': {'tipo': PJ},
    'HUGO - PF': {'tipo': PF},
    'PIRES': {'nome': 'PIRES EMPREENDIMENTOS LTDA', 'tipo': PJ},
    'ALLIANCE': {'tipo': PJ},
    'CLIP': {'tipo': PJ},
    'ANDRADE M. - LMF': {'tipo': PJ},
    'Bento - Roberto': {'tipo': PF},
    'Bento - Gitana': {'tipo': PF},
    'Bento - Mirante': {'tipo': PF},
    'Bento - Luciana': {'tipo': PF},
    'Bento - Ana': {'tipo': PF},
    'Bento - Salvino': {'tipo': PF},
    'Bento - Hamilton': {'tipo': PF},
}
ROTULOS = {rotulo.casefold(): spec for rotulo, spec in _ROTULOS.items()}

PARTICULAS = {'de', 'da', 'do', 'das', 'dos', 'e'}


def _texto(valor):
    """Célula → texto sem espaços sobrando. '-' é o "vazio" dos menus da planilha."""
    if valor is None:
        return ''
    texto = ' '.join(str(valor).split())
    return '' if texto == '-' else texto


def _decimal(valor, casas):
    if isinstance(valor, str):
        valor = _texto(valor).replace(',', '.')
    if valor is None or valor == '':
        return None
    try:
        return Decimal(str(valor)).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ValueError(f'número inválido: {valor!r}')


def _municipio(valor):
    """'CAMPINA GRANDE' → 'Campina Grande' — mesmo padrão já usado no cadastro."""
    palavras = _texto(valor).lower().split()
    return ' '.join(
        p if i and p in PARTICULAS else p.capitalize() for i, p in enumerate(palavras)
    )


def _vazio(valor):
    return valor is None or valor == ''


def _igual(a, b):
    if isinstance(a, str) and isinstance(b, str):
        return a.casefold() == b.casefold()
    return a == b


def _exibir(campo, valor):
    return formatar_moeda(valor) if campo == 'valor_mercado' else str(valor)


@dataclass
class Relatorio:
    linhas_lidas: int = 0
    em_branco: int = 0
    pessoas_criadas: list = field(default_factory=list)
    pessoas_existentes: list = field(default_factory=list)
    perfis_criados: list = field(default_factory=list)
    imoveis_criados: list = field(default_factory=list)
    imoveis_preenchidos: list = field(default_factory=list)
    imoveis_inalterados: list = field(default_factory=list)
    vinculos_criados: int = 0
    vinculos_inalterados: int = 0
    titulares_definidos: int = 0
    alugados: int = 0
    divergencias: list = field(default_factory=list)
    ignoradas: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    erros: list = field(default_factory=list)


class Command(BaseCommand):
    help = 'Carga única da planilha Controle Patrimonial (simula por padrão; --commit grava).'

    def add_arguments(self, parser):
        parser.add_argument('arquivo', help='Caminho do .xlsx.')
        parser.add_argument(
            '--commit',
            action='store_true',
            help='Grava de verdade. Sem esta opção o comando só simula.',
        )
        parser.add_argument(
            '--noinput', '--no-input',
            action='store_false',
            dest='interactive',
            help='Com --commit, não pede a confirmação digitada.',
        )

    def handle(self, *args, **options):
        caminho = Path(options['arquivo'])
        if not caminho.is_file():
            raise CommandError(f'Arquivo não encontrado: {caminho}')

        try:
            with warnings.catch_warnings():
                # openpyxl avisa que não lê os menus suspensos da planilha; não usamos.
                warnings.simplefilter('ignore', UserWarning)
                wb = openpyxl.load_workbook(caminho, data_only=True)
        except Exception as e:
            raise CommandError(f'Não foi possível abrir a planilha: {e}')

        linhas = self._ler_aba(wb, ABA_IMOVEIS, COLUNAS_IMOVEL)
        alugados = self._imoveis_com_contrato_ativo(wb)

        alvo = self._descrever_banco()
        self._pessoas = {}
        rel = Relatorio(linhas_lidas=len(linhas))

        with transaction.atomic():
            self._carregar(linhas, alugados, rel)
            self._imprimir(rel)

            gravar = options['commit'] and not rel.erros
            if gravar and options['interactive']:
                resposta = input(f'\nGravar em {alvo}? Digite "gravar" para confirmar: ')
                if resposta.strip().lower() != 'gravar':
                    gravar = False
                    self.stdout.write(self.style.WARNING('Cancelado.'))
            if not gravar:
                transaction.set_rollback(True)

        if rel.erros:
            raise CommandError(f'{len(rel.erros)} erro(s). Nada foi gravado.')
        if gravar:
            self.stdout.write(self.style.SUCCESS(f'\nCarga gravada em {alvo}.\n'))
        else:
            self.stdout.write(self.style.WARNING(
                '\nSIMULAÇÃO: nada foi gravado. Use --commit para gravar.\n'
            ))

    # ------------------------------------------------------------------ leitura

    def _ler_aba(self, wb, nome_aba, colunas):
        """Devolve [(nº da linha, {coluna: valor})], localizando colunas pelo nome."""
        if nome_aba not in wb.sheetnames:
            raise CommandError(f'Aba "{nome_aba}" não existe na planilha.')
        linhas = wb[nome_aba].iter_rows(min_row=LINHA_CABECALHO, values_only=True)
        cabecalho = [_texto(c) for c in next(linhas, ())]
        faltando = [c for c in colunas if c not in cabecalho]
        if faltando:
            raise CommandError(
                f'Aba "{nome_aba}": coluna(s) não encontrada(s) na linha '
                f'{LINHA_CABECALHO}: {", ".join(faltando)}'
            )
        return [
            (n, dict(zip(cabecalho, valores)))
            for n, valores in enumerate(linhas, start=LINHA_CABECALHO + 1)
        ]

    def _imoveis_com_contrato_ativo(self, wb):
        """Nomes dos imóveis com contrato ATIVO — usados só para o status inicial."""
        if ABA_CONTRATOS not in wb.sheetnames:
            return set()
        return {
            _texto(linha['Imóvel']).casefold()
            for _, linha in self._ler_aba(wb, ABA_CONTRATOS, ['Status', 'Imóvel'])
            if _texto(linha['Status']).upper() == 'ATIVO' and _texto(linha['Imóvel'])
        }

    def _descrever_banco(self):
        cfg = connection.settings_dict
        alvo = f'{cfg.get("NAME")} @ {cfg.get("HOST") or "arquivo local"}'
        ambiente = os.environ.get('RAILWAY_ENVIRONMENT_NAME', 'local (.env)')
        self.stdout.write(self.style.MIGRATE_HEADING(f'\nBanco alvo: {alvo}'))
        self.stdout.write(f'Ambiente:   {ambiente}')
        self.stdout.write(
            f'Hoje:       {Pessoa.objects.count()} pessoas · '
            f'{PerfilProprietario.objects.count()} perfis proprietário · '
            f'{Imovel.objects.count()} imóveis · '
            f'{ImovelProprietario.objects.count()} vínculos\n'
        )
        return alvo

    # ------------------------------------------------------------------- carga

    def _carregar(self, linhas, alugados, rel):
        vistos = {}
        for n, linha in linhas:
            nome = _texto(linha['Nome'])
            if not nome and not _texto(linha['Proprietário']):
                rel.em_branco += 1
                continue

            ref = f'linha {n} (ID {_texto(linha["ID"]) or "?"})'
            faltando = [c for c in COLUNAS_OBRIGATORIAS_NA_LINHA if not _texto(linha[c])]
            if faltando:
                rel.ignoradas.append(
                    f'{ref}: faltam {", ".join(faltando)} — "{nome or _texto(linha["Proprietário"])}"'
                )
                continue

            if nome.casefold() in vistos:
                rel.erros.append(f'{ref}: nome repetido na planilha (linha {vistos[nome.casefold()]}) — "{nome}"')
                continue
            vistos[nome.casefold()] = n

            descartados = [c for c in COLUNAS_SEM_DESTINO if _texto(linha.get(c))]
            if descartados:
                rel.avisos.append(f'{nome}: sem campo no sistema, não carregado — {", ".join(descartados)}')

            try:
                # Savepoint por linha: um erro aqui não invalida a transação e as
                # demais linhas continuam sendo avaliadas, para listar todos os erros.
                with transaction.atomic():
                    self._carregar_linha(nome, linha, alugados, rel)
            except ValidationError as e:
                rel.erros.append(f'{ref} "{nome}": {"; ".join(e.messages)}')
                self._pessoas.clear()  # pode conter objetos desfeitos pelo savepoint
            except (ValueError, IntegrityError) as e:
                rel.erros.append(f'{ref} "{nome}": {e}')
                self._pessoas.clear()

    def _carregar_linha(self, nome, linha, alugados, rel):
        rotulo_tipo = _texto(linha['Tipo']).upper()
        if rotulo_tipo not in TIPOS:
            raise ValueError(f'tipo de imóvel desconhecido: "{rotulo_tipo}"')

        rotulo_titular = _texto(linha['Situação da Escritura'])
        observacao = str(linha['OBSERVAÇÃO'] or '').strip()  # preserva quebras de linha
        dados = {
            'tipo': TIPOS[rotulo_tipo],
            'estado': _texto(linha['UF']).upper(),
            'municipio': _municipio(linha['Cidade']),
            'valor_mercado': _decimal(linha['Valor de Mercado'], 2),
            'observacoes': '' if observacao == '-' else observacao,
            'titular_registro': self._pessoa(rotulo_titular, rel) if rotulo_titular else None,
        }

        existentes = list(Imovel.objects.filter(nome__iexact=nome)[:2])
        if len(existentes) > 1:
            raise ValueError('há mais de um imóvel com este nome no banco')

        if existentes:
            imovel = existentes[0]
            self._preencher_vazios(imovel, dados, rel)
        else:
            imovel = Imovel(nome=nome, **{c: v for c, v in dados.items() if not _vazio(v)})
            if nome.casefold() in alugados:
                imovel.status = Imovel.Status.ALUGADO
                rel.alugados += 1
            self._salvar_imovel(imovel)
            if imovel.titular_registro_id:
                rel.titulares_definidos += 1

        participacao = self._vincular_proprietario(imovel, linha, rel)

        if not existentes:
            rel.imoveis_criados.append(
                f'{imovel.nome} — {imovel.municipio}/{imovel.estado} · {imovel.get_tipo_display()}'
                f' · {imovel.get_status_display()} · {participacao}'
                f' · titular: {imovel.titular_registro or "—"}'
            )

    def _preencher_vazios(self, imovel, dados, rel):
        """A planilha só completa o que está vazio; o que já existe no banco prevalece."""
        preenchidos = []
        for campo, novo in dados.items():
            if _vazio(novo):
                continue
            atual = getattr(imovel, campo)
            if _vazio(atual):
                setattr(imovel, campo, novo)
                preenchidos.append(campo)
            elif not _igual(atual, novo):
                rel.divergencias.append(
                    f'{imovel.nome} · {campo}: banco {_exibir(campo, atual)} × planilha {_exibir(campo, novo)}'
                )
        if preenchidos:
            self._salvar_imovel(imovel)
            if 'titular_registro' in preenchidos:
                rel.titulares_definidos += 1
            rel.imoveis_preenchidos.append(f'{imovel.nome} — preenchido: {", ".join(preenchidos)}')
        else:
            rel.imoveis_inalterados.append(imovel.nome)

    def _salvar_imovel(self, imovel):
        imovel._change_reason = MOTIVO_HISTORICO  # django-simple-history
        imovel.full_clean()
        imovel.save()

    def _vincular_proprietario(self, imovel, linha, rel):
        """Cria o vínculo de participação se faltar; devolve um resumo para o relatório."""
        rotulo = _texto(linha['Proprietário'])
        participacao = _decimal(linha['% de Participação'], 4)
        if not rotulo:
            rel.avisos.append(f'{imovel.nome}: sem proprietário na planilha — vínculo não criado')
            return 'sem proprietário'
        if participacao is None:
            rel.avisos.append(
                f'{imovel.nome}: sem % de participação — vínculo com {rotulo} não criado'
            )
            return f'{rotulo} (sem %)'

        pessoa = self._pessoa(rotulo, rel)
        perfil, criado = PerfilProprietario.objects.get_or_create(
            pessoa=pessoa, defaults={'interno': True}
        )
        if criado:
            rel.perfis_criados.append(rotulo)

        vinculo = ImovelProprietario.objects.filter(imovel=imovel, proprietario=perfil).first()
        if vinculo is None:
            vinculo = ImovelProprietario(imovel=imovel, proprietario=perfil, participacao=participacao)
            vinculo.full_clean()  # inclui a regra de soma ≤ 100% do model
            vinculo.save()
            rel.vinculos_criados += 1
        else:
            rel.vinculos_inalterados += 1
            if vinculo.participacao != participacao:
                rel.divergencias.append(
                    f'{imovel.nome} · participação de {rotulo}: banco '
                    f'{formatar_percentual(vinculo.participacao)} × planilha {formatar_percentual(participacao)}'
                )
        return f'{rotulo} {formatar_percentual(vinculo.participacao)}'

    def _pessoa(self, rotulo, rel):
        """Resolve o rótulo da planilha para uma Pessoa, criando-a se não existir."""
        chave = rotulo.casefold()
        if chave in self._pessoas:
            return self._pessoas[chave]

        spec = ROTULOS.get(chave, {})
        nome = spec.get('nome', rotulo)
        pessoa = None
        for filtro in ({'apelido__iexact': rotulo}, {'nome__iexact': rotulo}, {'nome__iexact': nome}):
            achadas = list(Pessoa.objects.filter(**filtro)[:2])
            if len(achadas) > 1:
                raise ValueError(f'o rótulo "{rotulo}" casa com mais de uma Pessoa no banco')
            if achadas:
                pessoa = achadas[0]
                break

        if pessoa is None:
            pessoa = Pessoa(nome=nome, apelido=rotulo, tipo=spec.get('tipo', PF))
            pessoa.full_clean()
            pessoa.save()
            rel.pessoas_criadas.append(f'{rotulo} ({pessoa.tipo})' + (f' — {nome}' if nome != rotulo else ''))
            if chave not in ROTULOS:
                rel.avisos.append(f'rótulo "{rotulo}" fora do de-para: criado como PF, confira no admin')
        else:
            if not pessoa.apelido and not _igual(pessoa.nome, rotulo):
                pessoa.apelido = rotulo
                pessoa.save(update_fields=['apelido', 'atualizado_em'])
            rel.pessoas_existentes.append(f'{rotulo} → {pessoa.nome}')

        self._pessoas[chave] = pessoa
        return pessoa

    # --------------------------------------------------------------- relatório

    def _imprimir(self, rel):
        validas = rel.linhas_lidas - rel.em_branco - len(rel.ignoradas)
        self.stdout.write(
            f'Aba {ABA_IMOVEIS}: {rel.linhas_lidas} linhas — {validas} válidas, '
            f'{rel.em_branco} em branco, {len(rel.ignoradas)} ignoradas'
        )

        secoes = [
            ('PESSOAS A CRIAR', rel.pessoas_criadas, '+'),
            ('PESSOAS JÁ EXISTENTES (reaproveitadas)', rel.pessoas_existentes, '='),
            ('IMÓVEIS A CRIAR', rel.imoveis_criados, '+'),
            ('IMÓVEIS EXISTENTES COMPLETADOS', rel.imoveis_preenchidos, '~'),
            ('IMÓVEIS EXISTENTES SEM ALTERAÇÃO', rel.imoveis_inalterados, '='),
            ('DIVERGÊNCIAS (mantido o valor do banco)', rel.divergencias, '!'),
            ('LINHAS IGNORADAS', rel.ignoradas, '!'),
            ('AVISOS', rel.avisos, '!'),
        ]
        for titulo, itens, marca in secoes:
            if itens:
                self.stdout.write(self.style.MIGRATE_HEADING(f'\n{titulo} ({len(itens)})'))
                for item in itens:
                    self.stdout.write(f'  {marca} {item}')

        if rel.erros:
            self.stdout.write(self.style.ERROR(f'\nERROS ({len(rel.erros)})'))
            for erro in rel.erros:
                self.stdout.write(self.style.ERROR(f'  x {erro}'))

        self.stdout.write(self.style.MIGRATE_HEADING('\nRESUMO'))
        self.stdout.write(
            f'  Pessoas:             {len(rel.pessoas_criadas)} a criar, '
            f'{len(rel.pessoas_existentes)} reaproveitadas'
        )
        self.stdout.write(f'  Perfis proprietário: {len(rel.perfis_criados)} a criar (interno = sim)')
        self.stdout.write(
            f'  Imóveis:             {len(rel.imoveis_criados)} a criar, '
            f'{len(rel.imoveis_preenchidos)} completados, {len(rel.imoveis_inalterados)} sem alteração'
        )
        self.stdout.write(
            f'  Vínculos:            {rel.vinculos_criados} a criar, {rel.vinculos_inalterados} já existentes'
        )
        self.stdout.write(f'  Titular de registro: {rel.titulares_definidos} definidos')
        self.stdout.write(f'  Status Alugado:      {rel.alugados} imóveis novos')

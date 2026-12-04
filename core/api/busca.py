"""Busca global (⌘K) em pessoas, imóveis, contratos e documentos.

O filtro roda em Python, sobre o texto normalizado (sem acento, minúsculo): "joao" encontra
"João" sem depender de extensão do Postgres, e o volume da holding (centenas de registros)
torna isso barato.
"""

import re
import unicodedata

from django.urls import NoReverseMatch, reverse
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from contratos.models import Contrato
from documentos.models import Documento
from imoveis.models import Imovel
from pessoas.models import Pessoa

LIMITE_POR_GRUPO = 5
MINIMO_DE_CARACTERES = 2


def normalizar(texto):
    sem_acento = unicodedata.normalize('NFKD', texto or '').encode('ascii', 'ignore').decode()
    return sem_acento.casefold()


def so_digitos(texto):
    return re.sub(r'\D', '', texto or '')


def _pontuar(termo, textos):
    """0 = algum texto começa com o termo, 1 = contém, None = não casa."""
    melhor = None
    for texto in textos:
        texto = normalizar(texto)
        if texto.startswith(termo):
            return 0
        if termo in texto:
            melhor = 1
    return melhor


def _melhores(termo, itens, textos_de):
    pontuados = []
    for item in itens:
        pontos = _pontuar(termo, textos_de(item))
        if pontos is not None:
            pontuados.append((pontos, item))
    pontuados.sort(key=lambda par: par[0])  # sort estável: mantém a ordenação do queryset no empate
    return [item for _, item in pontuados[:LIMITE_POR_GRUPO]]


class ResultadoBuscaSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=['pessoa', 'imovel', 'contrato', 'documento'])
    id = serializers.IntegerField()
    titulo = serializers.CharField()
    subtitulo = serializers.CharField(allow_blank=True)
    admin_url = serializers.CharField(allow_null=True)


class BuscaView(APIView):
    @extend_schema(
        parameters=[OpenApiParameter('q', str, required=True, description='Termo (mínimo 2 caracteres)')],
        responses={200: ResultadoBuscaSerializer(many=True)},
    )
    def get(self, request):
        q = request.query_params.get('q', '').strip()
        termo = normalizar(q)
        if len(termo) < MINIMO_DE_CARACTERES:
            return Response([])
        digitos = so_digitos(q) if len(so_digitos(q)) >= 3 else None

        user = request.user
        resultados = []

        def adicionar(tipo, obj, titulo, subtitulo):
            resultados.append({
                'tipo': tipo, 'id': obj.pk, 'titulo': titulo, 'subtitulo': subtitulo or '',
                'admin_url': _admin_url(obj) if user.is_superuser else None,
            })

        if user.has_perm('pessoas.view_pessoa'):
            for p in self._pessoas(termo, digitos):
                adicionar('pessoa', p, p.nome, ' · '.join(filter(None, [p.apelido, _cpf_cnpj(p.cpf_cnpj)])))

        if user.has_perm('imoveis.view_imovel'):
            imoveis = Imovel.objects.only(
                'nome', 'endereco', 'bairro', 'municipio', 'estado', 'matricula_cartorio', 'inscricao_municipal',
            )
            for i in _melhores(termo, imoveis, lambda i: [
                i.nome, i.endereco, i.bairro, i.municipio, i.matricula_cartorio, i.inscricao_municipal,
            ]):
                adicionar('imovel', i, i.nome, f'{i.municipio}/{i.estado}')

        if user.has_perm('contratos.view_contrato'):
            contratos = Contrato.objects.select_related('imovel', 'cliente__pessoa')
            for c in _melhores(termo, contratos, lambda c: [
                c.imovel.nome, c.cliente.pessoa.nome, c.cliente.pessoa.apelido,
            ]):
                adicionar('contrato', c, f'{c.imovel.nome} — {c.cliente.pessoa}', f'Início {c.data_inicio:%d/%m/%Y} · {c.status}')

        if user.has_perm('documentos.view_documento'):
            rotulos = dict(Documento.Tipo.choices)
            documentos = Documento.objects.only('tipo', 'descricao', 'arquivo', 'content_type', 'object_id')
            encontrados = _melhores(termo, documentos, lambda d: [d.descricao, rotulos.get(d.tipo, '')])
            for d in Documento.objects.filter(pk__in=[d.pk for d in encontrados]).prefetch_related('content_object'):
                adicionar('documento', d, d.descricao or rotulos.get(d.tipo, d.tipo), f'{rotulos.get(d.tipo, d.tipo)} · {d.content_object or "sem vínculo"}')

        return Response(ResultadoBuscaSerializer(resultados, many=True).data)

    def _pessoas(self, termo, digitos):
        pessoas = Pessoa.objects.filter(ativo=True).only('nome', 'apelido', 'cpf_cnpj')
        if digitos:
            por_documento = [p for p in pessoas if p.cpf_cnpj and digitos in p.cpf_cnpj]
            if por_documento:
                return por_documento[:LIMITE_POR_GRUPO]
        return _melhores(termo, pessoas, lambda p: [p.nome, p.apelido])


def _cpf_cnpj(digitos):
    if not digitos:
        return ''
    if len(digitos) == 11:
        return f'{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}'
    return f'{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/{digitos[8:12]}-{digitos[12:]}'


def _admin_url(obj):
    try:
        return reverse(f'admin:{obj._meta.app_label}_{obj._meta.model_name}_change', args=[obj.pk])
    except NoReverseMatch:
        return None

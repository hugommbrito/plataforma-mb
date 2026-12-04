from rest_framework.pagination import PageNumberPagination


class Paginacao(PageNumberPagination):
    """Para listas que crescem sem limite (documentos, tarefas, acessos, histórico).

    Imóveis, contratos, pessoas e perfis não usam paginação: o volume é pequeno e a SPA filtra e
    ordena no navegador.
    """

    page_size = 50
    page_size_query_param = 'tamanho'
    max_page_size = 200

import tempfile
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth.models import Group, User
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from config.utils import add_months
from contratos.models import Contrato
from core.api.excecoes import tratar_excecao
from core.models import RegistroAcesso
from core.papeis import GESTOR, LEITOR, sincronizar_papeis
from documentos.models import Documento
from imoveis.models import Imovel, ImovelProprietario
from pessoas.models import PerfilCliente, PerfilProprietario, Pessoa

SENHA = 'uma-senha-bem-comprida-123'


def _usuario(username, papel=None, **campos):
    user = User.objects.create_user(username, password=SENHA, **campos)
    if papel:
        user.groups.add(Group.objects.get(name=papel))
    return user


def _cliente(user=None):
    client = APIClient()
    if user:
        client.force_authenticate(user)
    return client


class PapeisTests(TestCase):
    def test_grupos_sao_criados_pelo_migrate(self):
        gestor = Group.objects.get(name=GESTOR)
        leitor = Group.objects.get(name=LEITOR)
        perms_gestor = {f'{p.content_type.app_label}.{p.codename}' for p in gestor.permissions.all()}
        perms_leitor = {f'{p.content_type.app_label}.{p.codename}' for p in leitor.permissions.all()}

        self.assertTrue({'imoveis.change_imovel', 'pessoas.add_pessoa', 'core.view_registroacesso'} <= perms_gestor)
        self.assertIn('documentos.view_documento', perms_leitor)
        self.assertTrue(all(p.split('.')[1].startswith('view_') for p in perms_leitor))
        self.assertNotIn('core.view_registroacesso', perms_leitor)
        self.assertFalse(any(p.startswith('auth.') for p in perms_gestor))

    def test_sincronizar_desfaz_alteracao_manual(self):
        leitor = Group.objects.get(name=LEITOR)
        leitor.permissions.clear()
        sincronizar_papeis()
        self.assertTrue(leitor.permissions.filter(codename='view_imovel').exists())


class PermissoesTests(TestCase):
    def test_anonimo_recebe_401(self):
        self.assertEqual(_cliente().get('/api/v1/meta/').status_code, 401)

    def test_usuario_sem_papel_recebe_403(self):
        self.assertEqual(_cliente(_usuario('sem')).get('/api/v1/meta/').status_code, 403)

    def test_leitor_le_mas_nao_ve_acessos(self):
        client = _cliente(_usuario('leitor', LEITOR))
        self.assertEqual(client.get('/api/v1/meta/').status_code, 200)
        self.assertEqual(client.get('/api/v1/dashboard/').status_code, 200)
        self.assertEqual(client.get('/api/v1/acessos/').status_code, 403)

    def test_gestor_e_superusuario_veem_acessos(self):
        self.assertEqual(_cliente(_usuario('gestor', GESTOR)).get('/api/v1/acessos/').status_code, 200)
        admin = User.objects.create_superuser('admin', password=SENHA)
        self.assertEqual(_cliente(admin).get('/api/v1/acessos/').status_code, 200)

    def test_schema_so_para_superusuario(self):
        self.assertEqual(_cliente(_usuario('gestor', GESTOR)).get('/api/schema/').status_code, 403)
        admin = User.objects.create_superuser('admin', password=SENHA)
        self.assertEqual(_cliente(admin).get('/api/schema/').status_code, 200)


class AuthTests(TestCase):
    def setUp(self):
        cache.clear()  # throttle do login
        self.client = APIClient(enforce_csrf_checks=True)
        self.client.get('/api/v1/auth/csrf/')
        self.csrf = self.client.cookies['csrftoken'].value

    def _login(self, username, senha=SENHA, csrf=True):
        headers = {'HTTP_X_CSRFTOKEN': self.csrf} if csrf else {}
        return self.client.post('/api/v1/auth/login/', {'username': username, 'password': senha}, format='json', **headers)

    def test_login_me_logout(self):
        _usuario('ana', LEITOR, first_name='Ana', last_name='Souza')

        resposta = self._login('ana')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['papel'], 'Leitor')
        self.assertFalse(resposta.json()['pode_editar'])

        me = self.client.get('/api/v1/auth/me/').json()
        self.assertEqual(me['nome'], 'Ana Souza')
        self.assertEqual(me['ambiente'], {'nome': 'Local', 'tom': 'success'})

        # O login gira o token CSRF; a SPA lê o cookie de novo a cada request.
        csrf = self.client.cookies['csrftoken'].value
        self.assertEqual(self.client.post('/api/v1/auth/logout/', HTTP_X_CSRFTOKEN=csrf).status_code, 204)
        self.assertEqual(self.client.get('/api/v1/auth/me/').status_code, 401)

        acoes = list(RegistroAcesso.objects.order_by('momento').values_list('acao', flat=True))
        self.assertEqual(acoes, ['LOGIN', 'LOGOUT'])

    def test_login_sem_csrf_e_recusado(self):
        _usuario('ana', LEITOR)
        self.assertEqual(self._login('ana', csrf=False).status_code, 403)

    def test_senha_errada(self):
        _usuario('ana', LEITOR)
        resposta = self._login('ana', senha='errada')
        self.assertEqual(resposta.status_code, 400)
        registro = RegistroAcesso.objects.get()
        self.assertEqual(registro.acao, 'LOGIN_FALHOU')
        self.assertIsNone(registro.usuario)
        self.assertIn('ana', registro.detalhe)

    def test_usuario_sem_papel_nao_entra(self):
        _usuario('sem')
        self.assertEqual(self._login('sem').status_code, 403)
        self.assertEqual(self.client.get('/api/v1/auth/me/').status_code, 401)

    def test_throttle_de_login(self):
        for _ in range(5):
            self._login('ninguem', senha='x')
        self.assertEqual(self._login('ninguem', senha='x').status_code, 429)

    def test_troca_de_senha(self):
        user = _usuario('ana', LEITOR)
        self._login('ana')
        csrf = self.client.cookies['csrftoken'].value
        url = '/api/v1/auth/senha/'

        errada = self.client.post(url, {'senha_atual': 'x', 'nova_senha': 'outra-senha-comprida-9'}, format='json', HTTP_X_CSRFTOKEN=csrf)
        self.assertIn('senha_atual', errada.json())
        fraca = self.client.post(url, {'senha_atual': SENHA, 'nova_senha': '123'}, format='json', HTTP_X_CSRFTOKEN=csrf)
        self.assertIn('nova_senha', fraca.json())

        ok = self.client.post(url, {'senha_atual': SENHA, 'nova_senha': 'outra-senha-comprida-9'}, format='json', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(ok.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password('outra-senha-comprida-9'))
        self.assertEqual(self.client.get('/api/v1/auth/me/').status_code, 200)  # sessão continua válida


class MetaTests(TestCase):
    def test_meta(self):
        dados = _cliente(_usuario('leitor', LEITOR)).get('/api/v1/meta/').json()
        self.assertIn({'valor': 'AL', 'label': 'Alugado'}, dados['enums']['imovel_status'])
        self.assertEqual(dados['caracteristicas_schema']['AP'][0]['campo'], 'andar')
        self.assertIn('MA', dados['tipos_por_entidade']['imovel'])
        self.assertIn('imovel', [e['chave'] for e in dados['entidades_documentaveis']])
        self.assertEqual(len(dados['ufs']), 27)

    def test_municipios(self):
        for nome, uf, municipio in [('A', 'PB', 'João Pessoa'), ('B', 'PB', 'Cabedelo'), ('C', 'PE', 'Recife'), ('D', 'PB', 'Cabedelo')]:
            Imovel.objects.create(nome=nome, tipo='AP', estado=uf, municipio=municipio)
        client = _cliente(_usuario('leitor', LEITOR))
        self.assertEqual(client.get('/api/v1/meta/municipios/').json(), {'PB': ['Cabedelo', 'João Pessoa'], 'PE': ['Recife']})
        self.assertEqual(client.get('/api/v1/meta/municipios/?uf=pe').json(), {'PE': ['Recife']})


class BuscaTests(TestCase):
    def setUp(self):
        self.joao = Pessoa.objects.create(nome='João da Silva', apelido='Joãozinho', cpf_cnpj='12345678901')
        Pessoa.objects.create(nome='Maria Oliveira')
        Pessoa.objects.create(nome='João Inativo', ativo=False)
        self.imovel = Imovel.objects.create(nome='Apto Tambaú', tipo='AP', estado='PB', municipio='João Pessoa')
        self.client = _cliente(_usuario('leitor', LEITOR))

    def _buscar(self, q):
        return self.client.get('/api/v1/busca/', {'q': q}).json()

    def test_ignora_acento_e_caixa(self):
        titulos = [(r['tipo'], r['titulo']) for r in self._buscar('JOAO')]
        self.assertIn(('pessoa', 'João da Silva'), titulos)
        self.assertIn(('imovel', 'Apto Tambaú'), titulos)  # pelo município
        self.assertNotIn(('pessoa', 'João Inativo'), titulos)

    def test_busca_por_cpf_formatado(self):
        resultado = self._buscar('123.456')
        self.assertEqual([(r['tipo'], r['id']) for r in resultado], [('pessoa', self.joao.pk)])
        self.assertIn('123.456.789-01', resultado[0]['subtitulo'])

    def test_termo_curto_nao_busca(self):
        self.assertEqual(self._buscar('j'), [])

    def test_admin_url_so_para_superusuario(self):
        self.assertIsNone(self._buscar('tambau')[0]['admin_url'])
        admin = User.objects.create_superuser('admin', password=SENHA)
        resultado = _cliente(admin).get('/api/v1/busca/', {'q': 'tambau'}).json()
        self.assertEqual(resultado[0]['admin_url'], f'/admin/imoveis/imovel/{self.imovel.pk}/change/')


class DashboardTests(TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        midia = override_settings(MEDIA_ROOT=pasta.name)
        midia.enable()
        self.addCleanup(midia.disable)

    def test_kpis_e_listas(self):
        hoje = timezone.localdate()
        familia = PerfilProprietario.objects.create(pessoa=Pessoa.objects.create(nome='Família'), interno=True)
        alugado = Imovel.objects.create(
            nome='Alugado', tipo='AP', estado='PB', municipio='João Pessoa', status='AL',
            valor_mercado=Decimal('500000'), area=Decimal('80'), endereco='Rua A', titular_registro=familia.pessoa,
        )
        ImovelProprietario.objects.create(imovel=alugado, proprietario=familia, participacao=Decimal('0.5'))
        Imovel.objects.create(nome='Vago', tipo='CA', estado='PE', municipio='Recife', status='DI', valor_mercado=Decimal('300000'))
        Imovel.objects.create(nome='Vendido', tipo='CA', estado='PE', municipio='Recife', status='VD', valor_mercado=Decimal('999999'))
        Imovel.objects.create(nome='Inativo', tipo='TE', estado='PE', municipio='Recife', status='IN')

        cliente = PerfilCliente.objects.create(pessoa=Pessoa.objects.create(nome='Inquilino'))
        # Vence daqui a ~1 mês (12 meses a partir de 11 meses atrás).
        contrato = Contrato.objects.create(
            imovel=alugado, cliente=cliente, data_inicio=add_months(hoje, -11), vigencia=12,
            valor_aluguel=Decimal('2500'), dia_vencimento=5,
        )
        Contrato.objects.create(  # rescindido: fora de tudo
            imovel=alugado, cliente=cliente, data_inicio=add_months(hoje, -30), vigencia=12,
            valor_aluguel=Decimal('2000'), dia_vencimento=5, rescindido_em=add_months(hoje, -20),
        )
        doc = Documento.objects.create(
            tipo='SE', vencimento=hoje + timedelta(days=10), arquivo=ContentFile(b'x', name='apolice.pdf'),
            content_type=ContentType.objects.get_for_model(Contrato), object_id=contrato.pk,
        )
        Documento.objects.create(  # vencido há muito: fora da lista
            tipo='SE', vencimento=hoje - timedelta(days=400), arquivo=ContentFile(b'x', name='antiga.pdf'),
            content_type=ContentType.objects.get_for_model(Contrato), object_id=contrato.pk,
        )

        dados = _cliente(_usuario('leitor', LEITOR)).get('/api/v1/dashboard/').json()
        kpis = dados['kpis']

        self.assertEqual(kpis['total_imoveis'], 3)  # sem o vendido
        self.assertEqual((kpis['imoveis_locaveis'], kpis['imoveis_alugados']), (2, 1))
        self.assertEqual(Decimal(kpis['ocupacao']), Decimal('0.5'))
        self.assertEqual(Decimal(kpis['valor_mercado_total']), Decimal('800000'))
        self.assertEqual(Decimal(kpis['valor_interno_total']), Decimal('250000'))
        self.assertEqual(kpis['contratos_vigentes'], 1)
        self.assertEqual(Decimal(kpis['aluguel_mensal_contratado']), Decimal('2500'))

        self.assertEqual([c['id'] for c in dados['contratos_vencendo']], [contrato.pk])
        self.assertEqual([(d['id'], d['dias']) for d in dados['documentos_vencendo']], [(doc.pk, 10)])
        self.assertEqual({i['nome'] for i in dados['cadastro_incompleto']}, {'Vago', 'Inativo'})
        self.assertIn({'uf': 'PE', 'total': 2, 'valor_mercado': '300000.00'}, dados['por_uf'])


class AcessosTests(TestCase):
    def test_exportacao_e_listagem_com_filtro(self):
        gestor = _usuario('gestor', GESTOR)
        leitor = _usuario('leitor', LEITOR)
        resposta = _cliente(leitor).post('/api/v1/acessos/exportacao/', {'tela': 'Imóveis', 'linhas': 47}, format='json')
        self.assertEqual(resposta.status_code, 204)

        dados = _cliente(gestor).get('/api/v1/acessos/', {'acao': 'EXPORTACAO', 'usuario': 'leitor'}).json()
        self.assertEqual(dados['count'], 1)
        self.assertEqual(dados['results'][0]['detalhe'], 'Imóveis (47 linhas)')
        self.assertEqual(dados['results'][0]['usuario'], 'leitor')

    def test_ip_usa_o_ultimo_item_do_x_forwarded_for(self):
        leitor = _usuario('leitor', LEITOR)
        _cliente(leitor).post(
            '/api/v1/acessos/exportacao/', {'tela': 'X', 'linhas': 1}, format='json',
            HTTP_X_FORWARDED_FOR='1.1.1.1, 200.10.20.30',
        )
        self.assertEqual(RegistroAcesso.objects.get().ip, '200.10.20.30')


class ExcecoesTests(TestCase):
    def test_protected_error_vira_409(self):
        pessoa = Pessoa.objects.create(nome='Dona')
        PerfilProprietario.objects.create(pessoa=pessoa)
        from django.db.models import ProtectedError
        try:
            pessoa.delete()
        except ProtectedError as exc:
            resposta = tratar_excecao(exc, {})
        self.assertEqual(resposta.status_code, 409)
        self.assertEqual(resposta.data['vinculados'], ['Proprietário: Dona'])


class SpaTests(TestCase):
    def test_sem_build_responde_404_explicativo(self):
        with override_settings(FRONTEND_DIST=Path('/nao/existe')):
            resposta = self.client.get('/imoveis/12')
        self.assertEqual(resposta.status_code, 404)
        self.assertIn('npm run dev', resposta.content.decode())

    def test_rotas_da_spa_devolvem_index(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, 'index.html').write_text('<div id="root"></div>')
            with override_settings(FRONTEND_DIST=Path(pasta)):
                for rota in ['/', '/imoveis/12', '/relatorios/patrimonial']:
                    resposta = self.client.get(rota)
                    self.assertEqual(resposta.status_code, 200, rota)
                    self.assertIn('no-cache', resposta['Cache-Control'])
                self.assertEqual(self.client.get('/api/v1/nao-existe/').status_code, 404)
                self.assertEqual(self.client.get('/admin').status_code, 301)


class SaudeTests(TestCase):
    def test_healthcheck_sem_login(self):
        self.assertEqual(APIClient().get('/api/v1/saude/').json(), {'status': 'ok'})


class ArmazenamentoNosTestesTests(TestCase):
    def test_testes_nunca_usam_o_r2(self):
        """O .env local aponta para o bucket de dev; testes que criam Documento não podem subir arquivos."""
        from django.core.files.storage import FileSystemStorage, default_storage

        self.assertIsInstance(default_storage, FileSystemStorage)

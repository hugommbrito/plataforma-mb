from datetime import date

from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from documentos.models import Documento, _documento_upload_path
from imoveis.models import Imovel
from pessoas.models import PerfilFiador, Pessoa


class UploadPathTests(TestCase):
    def test_documento_de_fiador_vai_para_a_pasta_do_perfil(self):
        """Regressão: a chave 'perfilfíador' (com acento) nunca casava e o arquivo ia para documentos/."""
        fiador = PerfilFiador.objects.create(pessoa=Pessoa.objects.create(nome='João da Silva', apelido='João'))
        documento = Documento(tipo=Documento.Tipo.IDENTIDADE, content_object=fiador)

        caminho = _documento_upload_path(documento, 'rg.PDF')

        hoje = date.today().strftime('%Y.%m.%d')
        self.assertEqual(
            caminho,
            f'pessoas/joao/perfil-fiador/documento-de-identidade/{hoje} - Documento de Identidade - João.pdf',
        )


class DocumentoCleanTests(TestCase):
    def test_vencimento_obrigatorio_para_seguro(self):
        with self.assertRaises(ValidationError):
            Documento(tipo=Documento.Tipo.SEGURO).clean()
        Documento(tipo=Documento.Tipo.SEGURO, vencimento=date(2027, 1, 1)).clean()


class AjaxObjetosTests(TestCase):
    def setUp(self):
        self.url = reverse('documentos:ajax_objetos')
        self.imovel = Imovel.objects.create(nome='Apto Centro', tipo='AP', estado='PB', municipio='João Pessoa')
        self.ct_imovel = ContentType.objects.get_for_model(Imovel)

    def _get(self, usuario, content_type):
        self.client.force_login(usuario)
        return self.client.get(self.url, {'ct': content_type.pk}).json()

    def test_lista_objetos_e_tipos_da_entidade(self):
        admin = User.objects.create_superuser('admin', password='x')
        dados = self._get(admin, self.ct_imovel)
        self.assertEqual([o['id'] for o in dados['objetos']], [self.imovel.pk])
        self.assertIn({'valor': 'MA', 'label': 'Matrícula'}, dados['tipos'])

    def test_recusa_models_que_nao_aceitam_documentos(self):
        """Antes listava qualquer tabela, inclusive usuários e sessões."""
        admin = User.objects.create_superuser('admin', password='x')
        dados = self._get(admin, ContentType.objects.get_for_model(User))
        self.assertEqual(dados, {'objetos': [], 'tipos': []})

    def test_exige_permissao_de_visualizacao(self):
        staff = User.objects.create_user('staff', password='x', is_staff=True)
        self.assertEqual(self._get(staff, self.ct_imovel), {'objetos': [], 'tipos': []})

        staff.user_permissions.add(Permission.objects.get(codename='view_imovel'))
        staff = User.objects.get(pk=staff.pk)  # descarta o cache de permissões
        self.assertEqual(len(self._get(staff, self.ct_imovel)['objetos']), 1)

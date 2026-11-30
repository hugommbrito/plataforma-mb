from django.test import TestCase

from .forms import PessoaForm
from .models import Pessoa


class CpfCnpjOpcionalTests(TestCase):
    """Sem documento é NULL, então várias pessoas podem ficar sem CPF/CNPJ."""

    def test_varias_pessoas_sem_documento_coexistem(self):
        Pessoa.objects.create(nome='Sem documento 1')
        Pessoa.objects.create(nome='Sem documento 2', cpf_cnpj='')

        self.assertEqual(Pessoa.objects.filter(cpf_cnpj__isnull=True).count(), 2)

    def test_form_grava_null_quando_documento_fica_em_branco(self):
        Pessoa.objects.create(nome='Já existente sem documento')

        form = PessoaForm(data={'tipo': 'PF', 'nome': 'Nova pessoa', 'cpf_cnpj': '', 'ativo': 'on'})

        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.save().cpf_cnpj)

    def test_documento_preenchido_continua_unico(self):
        Pessoa.objects.create(nome='Primeira', cpf_cnpj='12345678901')

        form = PessoaForm(data={'tipo': 'PF', 'nome': 'Segunda', 'cpf_cnpj': '123.456.789-01', 'ativo': 'on'})

        self.assertFalse(form.is_valid())
        self.assertIn('cpf_cnpj', form.errors)

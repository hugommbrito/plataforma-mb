from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from config.unfold_config import environment_callback
from core.models import RegistroAcesso, registrar_acesso
from core.papeis import papel_de, pode_editar

from .permissions import TemPapel


class AmbienteSerializer(serializers.Serializer):
    nome = serializers.CharField()
    tom = serializers.ChoiceField(choices=['danger', 'info', 'success'])


class UsuarioSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    nome = serializers.CharField()
    papel = serializers.ChoiceField(choices=['Superusuário', 'Gestor', 'Leitor'])
    pode_editar = serializers.BooleanField()
    is_superuser = serializers.BooleanField()
    ambiente = AmbienteSerializer()
    ia_disponivel = serializers.BooleanField()


def dados_do_usuario(request):
    user = request.user
    nome_ambiente, tom = environment_callback(request)
    return UsuarioSerializer({
        'id': user.pk,
        'username': user.get_username(),
        'nome': user.get_full_name() or user.get_username(),
        'papel': papel_de(user),
        'pode_editar': pode_editar(user),
        'is_superuser': user.is_superuser,
        'ambiente': {'nome': nome_ambiente, 'tom': tom},
        'ia_disponivel': bool(getattr(settings, 'ANTHROPIC_API_KEY', '')),
    }).data


class CsrfView(APIView):
    """Define o cookie csrftoken. A SPA chama ao abrir, antes do primeiro POST."""

    permission_classes = [AllowAny]

    @extend_schema(responses={204: None})
    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(style={'input_type': 'password'}, trim_whitespace=False)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    @extend_schema(request=LoginSerializer, responses={200: UsuarioSerializer})
    def post(self, request):
        # O DRF só cobra CSRF de usuários já autenticados; no login, cobramos explicitamente.
        SessionAuthentication().enforce_csrf(request)
        dados = LoginSerializer(data=request.data)
        dados.is_valid(raise_exception=True)
        username = dados.validated_data['username']

        user = authenticate(request, username=username, password=dados.validated_data['password'])
        if user is None:
            registrar_acesso(request, RegistroAcesso.Acao.LOGIN_FALHOU, detalhe=f'Usuário informado: {username}')
            return Response({'detail': 'Usuário ou senha inválidos.'}, status=status.HTTP_400_BAD_REQUEST)
        if papel_de(user) is None:
            registrar_acesso(request, RegistroAcesso.Acao.LOGIN_FALHOU, usuario=user, detalhe='Usuário sem papel')
            return Response(
                {'detail': 'Seu usuário não tem acesso à plataforma. Fale com o administrador.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        login(request, user)
        registrar_acesso(request, RegistroAcesso.Acao.LOGIN)
        return Response(dados_do_usuario(request))


class LogoutView(APIView):
    permission_classes = [TemPapel]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        registrar_acesso(request, RegistroAcesso.Acao.LOGOUT)
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [TemPapel]

    @extend_schema(responses={200: UsuarioSerializer})
    def get(self, request):
        return Response(dados_do_usuario(request))


class TrocaSenhaSerializer(serializers.Serializer):
    senha_atual = serializers.CharField(trim_whitespace=False)
    nova_senha = serializers.CharField(trim_whitespace=False)

    def validate_senha_atual(self, valor):
        if not self.context['request'].user.check_password(valor):
            raise serializers.ValidationError('Senha atual incorreta.')
        return valor

    def validate_nova_senha(self, valor):
        try:
            validate_password(valor, self.context['request'].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return valor


class TrocaSenhaView(APIView):
    permission_classes = [TemPapel]

    @extend_schema(
        request=TrocaSenhaSerializer,
        responses={200: inline_serializer('SenhaAlterada', {'detail': serializers.CharField()})},
    )
    def post(self, request):
        dados = TrocaSenhaSerializer(data=request.data, context={'request': request})
        dados.is_valid(raise_exception=True)
        request.user.set_password(dados.validated_data['nova_senha'])
        request.user.save(update_fields=['password'])
        update_session_auth_hash(request, request.user)  # mantém esta sessão; as demais caem
        return Response({'detail': 'Senha alterada.'})

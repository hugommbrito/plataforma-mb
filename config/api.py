"""Rotas da API (/api/v1/). Cada app ganha seu pacote api/ e entra aqui conforme as entregas."""

from django.urls import path

from core.api import acessos, auth, busca, dashboard, meta, saude

urlpatterns = [
    path('saude/', saude.SaudeView.as_view(), name='saude'),
    path('auth/csrf/', auth.CsrfView.as_view(), name='auth-csrf'),
    path('auth/login/', auth.LoginView.as_view(), name='auth-login'),
    path('auth/logout/', auth.LogoutView.as_view(), name='auth-logout'),
    path('auth/me/', auth.MeView.as_view(), name='auth-me'),
    path('auth/senha/', auth.TrocaSenhaView.as_view(), name='auth-senha'),
    path('meta/', meta.MetaView.as_view(), name='meta'),
    path('meta/municipios/', meta.MunicipiosView.as_view(), name='meta-municipios'),
    path('busca/', busca.BuscaView.as_view(), name='busca'),
    path('dashboard/', dashboard.DashboardView.as_view(), name='dashboard'),
    path('acessos/', acessos.RegistroAcessoListView.as_view(), name='acessos'),
    path('acessos/exportacao/', acessos.ExportacaoView.as_view(), name='acessos-exportacao'),
]

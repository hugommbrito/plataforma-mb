import type { QueryClient } from '@tanstack/react-query'
import {
  createRootRouteWithContext,
  createRoute,
  createRouter,
  lazyRouteComponent,
  Outlet,
  redirect,
  useRouteContext,
} from '@tanstack/react-router'
import { ErroApi } from '@/api/client'
import { consultas } from '@/api/consultas'
import { AppShell } from '@/components/shell/AppShell'
import { Toaster } from '@/components/ui/sonner'
import { podeVerAcessos } from '@/navegacao'
import { PaginaErro, PaginaNaoEncontrada } from '@/paginas/Erros'
import { PaginaLogin } from '@/paginas/Login'

// Rotas declaradas em código (sem geração de arquivo). Cada entrega acrescenta as suas aqui.
// Páginas carregadas sob demanda: o JS de cada uma (ex.: gráficos) só baixa quando ela é aberta.

interface Contexto {
  queryClient: QueryClient
}

const raiz = createRootRouteWithContext<Contexto>()({
  component: () => (
    <>
      <Outlet />
      <Toaster richColors closeButton position="top-right" />
    </>
  ),
  notFoundComponent: PaginaNaoEncontrada,
  errorComponent: PaginaErro,
})

const login = createRoute({
  getParentRoute: () => raiz,
  path: '/login',
  validateSearch: (busca: Record<string, unknown>): { voltar?: string } => ({
    voltar: typeof busca.voltar === 'string' && busca.voltar.startsWith('/') ? busca.voltar : undefined,
  }),
  component: PaginaLogin,
})

// Layout das páginas autenticadas: carrega /auth/me antes de renderizar; sem sessão, vai ao login.
const autenticado = createRoute({
  getParentRoute: () => raiz,
  id: 'autenticado',
  beforeLoad: async ({ context, location }) => {
    try {
      const me = await context.queryClient.ensureQueryData(consultas.me())
      return { me }
    } catch (erro) {
      // 401: sem sessão. 403: sessão de um usuário que perdeu o papel (o login explica o motivo).
      if (erro instanceof ErroApi && (erro.status === 401 || erro.status === 403)) {
        throw redirect({ to: '/login', search: { voltar: location.href } })
      }
      throw erro
    }
  },
  component: function LayoutAutenticado() {
    const { me } = useRouteContext({ from: autenticado.id })
    return <AppShell me={me} />
  },
})

const dashboard = createRoute({
  getParentRoute: () => autenticado,
  path: '/',
  component: lazyRouteComponent(() => import('@/paginas/Dashboard'), 'PaginaDashboard'),
})

const acessos = createRoute({
  getParentRoute: () => autenticado,
  path: '/acessos',
  validateSearch: (
    busca: Record<string, unknown>,
  ): { pagina?: number; acao?: string; usuario?: string; de?: string; ate?: string } => ({
    pagina: Number(busca.pagina) > 0 ? Number(busca.pagina) : undefined,
    acao: typeof busca.acao === 'string' ? busca.acao : undefined,
    usuario: typeof busca.usuario === 'string' ? busca.usuario : undefined,
    de: typeof busca.de === 'string' ? busca.de : undefined,
    ate: typeof busca.ate === 'string' ? busca.ate : undefined,
  }),
  beforeLoad: ({ context }) => {
    if (!podeVerAcessos(context.me)) throw redirect({ to: '/' })
  },
  component: lazyRouteComponent(() => import('@/paginas/Acessos'), 'PaginaAcessos'),
})

const conta = createRoute({
  getParentRoute: () => autenticado,
  path: '/conta',
  component: lazyRouteComponent(() => import('@/paginas/Conta'), 'PaginaConta'),
})

const arvore = raiz.addChildren([login, autenticado.addChildren([dashboard, acessos, conta])])

export function criarRouter(queryClient: QueryClient) {
  return createRouter({
    routeTree: arvore,
    context: { queryClient },
    defaultPreload: 'intent',
    defaultPreloadStaleTime: 0, // o cache é do TanStack Query
    scrollRestoration: true,
  })
}

declare module '@tanstack/react-router' {
  interface Register {
    router: ReturnType<typeof criarRouter>
  }
}

export const rotas = { acessos, autenticado, login }

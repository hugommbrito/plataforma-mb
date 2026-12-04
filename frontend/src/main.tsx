import '@fontsource-variable/inter'
import './styles/index.css'
import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider } from '@tanstack/react-router'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { toast } from 'sonner'
import { ErroApi } from '@/api/client'
import { TooltipProvider } from '@/components/ui/tooltip'
import { PrivacidadeProvider } from '@/lib/privacidade'
import { TemaProvider } from '@/lib/tema'
import { criarRouter } from '@/router'

// Sessão expirada no meio do uso (401 em qualquer chamada): volta ao login e depois à mesma página.
function aoPerderSessao(erro: unknown) {
  if (erro instanceof ErroApi && erro.status === 401 && window.location.pathname !== '/login') {
    window.location.assign(
      `/login?voltar=${encodeURIComponent(window.location.pathname + window.location.search)}`,
    )
    return true
  }
  return false
}

const queryClient: QueryClient = new QueryClient({
  queryCache: new QueryCache({
    // /auth/me é tratado pelo próprio roteador (rota 'autenticado'), sem recarregar a página.
    onError: (erro, consulta) => consulta.queryKey[0] !== 'me' && aoPerderSessao(erro),
  }),
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      refetchOnWindowFocus: true,
      // Não repete 4xx (permissão, validação, não encontrado): só falhas de rede/servidor.
      retry: (tentativas, erro) => !(erro instanceof ErroApi && erro.status < 500) && tentativas < 2,
    },
  },
  mutationCache: new MutationCache({
    onError: (erro, _variaveis, _contexto, mutacao) => {
      if (aoPerderSessao(erro)) return
      // Mutações que tratam o próprio erro (ex.: erros por campo no formulário) marcam meta.silencioso.
      if (mutacao.meta?.silencioso) return
      toast.error(erro instanceof Error ? erro.message : 'Algo deu errado.')
    },
  }),
})

const router = criarRouter(queryClient)

// biome-ignore lint/style/noNonNullAssertion: o index.html sempre tem #root
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <TemaProvider>
      <PrivacidadeProvider>
        <QueryClientProvider client={queryClient}>
          <TooltipProvider delayDuration={300}>
            <RouterProvider router={router} />
          </TooltipProvider>
        </QueryClientProvider>
      </PrivacidadeProvider>
    </TemaProvider>
  </StrictMode>,
)

import { keepPreviousData, queryOptions } from '@tanstack/react-query'
import { api, dados } from './client'
import type { components, operations } from './schema'

export type Usuario = components['schemas']['Usuario']
export type Meta = components['schemas']['Meta']
export type Dashboard = components['schemas']['Dashboard']
export type ResultadoBusca = components['schemas']['ResultadoBusca']
export type RegistroAcesso = components['schemas']['RegistroAcesso']
export type AcaoAcesso = components['schemas']['AcaoEnum']
export type FiltrosAcessos = NonNullable<operations['acessos_list']['parameters']['query']>

export const consultas = {
  me: () =>
    queryOptions({
      queryKey: ['me'],
      queryFn: () => dados(api.GET('/api/v1/auth/me/')),
      staleTime: 5 * 60_000,
      retry: false,
    }),

  // Muda só com deploy: uma busca por sessão.
  meta: () =>
    queryOptions({
      queryKey: ['meta'],
      queryFn: () => dados(api.GET('/api/v1/meta/')),
      staleTime: Number.POSITIVE_INFINITY,
    }),

  dashboard: () =>
    queryOptions({
      queryKey: ['dashboard'],
      queryFn: () => dados(api.GET('/api/v1/dashboard/')),
    }),

  busca: (q: string) =>
    queryOptions({
      queryKey: ['busca', q],
      queryFn: ({ signal }) => dados(api.GET('/api/v1/busca/', { params: { query: { q } }, signal })),
      enabled: q.trim().length >= 2,
      placeholderData: keepPreviousData,
      staleTime: 30_000,
    }),

  acessos: (filtros: FiltrosAcessos) =>
    queryOptions({
      queryKey: ['acessos', filtros],
      queryFn: () => dados(api.GET('/api/v1/acessos/', { params: { query: filtros } })),
      placeholderData: keepPreviousData,
    }),
}

declare module '@tanstack/react-query' {
  interface Register {
    // Mutação que trata o próprio erro (ex.: mensagens por campo) e dispensa o toast global.
    mutationMeta: { silencioso?: boolean }
  }
}

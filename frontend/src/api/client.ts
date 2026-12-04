import createClient, { type Middleware } from 'openapi-fetch'
import type { paths } from './schema'

// Cliente tipado gerado do OpenAPI do Django (npm run gen:api). Mesma origem: o cookie de sessão
// vai automaticamente; nos métodos que alteram dados, o token CSRF vai no cabeçalho X-CSRFToken.

const METODOS_SEGUROS = new Set(['GET', 'HEAD', 'OPTIONS'])

export function lerCookie(nome: string): string | null {
  const par = document.cookie.split('; ').find((c) => c.startsWith(`${nome}=`))
  return par ? decodeURIComponent(par.slice(nome.length + 1)) : null
}

const csrf: Middleware = {
  onRequest({ request }) {
    if (!METODOS_SEGUROS.has(request.method)) {
      // Lido a cada request: o Django troca o token no login.
      const token = lerCookie('csrftoken')
      if (token) request.headers.set('X-CSRFToken', token)
    }
    return request
  },
}

export const api = createClient<paths>({ baseUrl: '', credentials: 'same-origin' })
api.use(csrf)

/** Erro de API com status e corpo ({detail} ou {campo: [mensagens]}). */
export class ErroApi extends Error {
  constructor(
    readonly status: number,
    readonly corpo: unknown,
  ) {
    super(mensagemDoCorpo(corpo) ?? `Erro ${status}`)
    this.name = 'ErroApi'
  }

  /** Erros por campo, no formato do DRF. */
  get campos(): Record<string, string[]> {
    if (!this.corpo || typeof this.corpo !== 'object') return {}
    const campos: Record<string, string[]> = {}
    for (const [chave, valor] of Object.entries(this.corpo)) {
      if (chave !== 'detail' && Array.isArray(valor)) campos[chave] = valor.map(String)
    }
    return campos
  }
}

function mensagemDoCorpo(corpo: unknown): string | null {
  if (!corpo || typeof corpo !== 'object') return null
  if ('detail' in corpo && typeof corpo.detail === 'string') return corpo.detail
  const primeiro = Object.values(corpo).find(Array.isArray)
  return primeiro?.length ? String(primeiro[0]) : null
}

/**
 * Desembrulha a resposta do openapi-fetch: devolve os dados ou lança ErroApi.
 * Uso: const me = await dados(api.GET('/api/v1/auth/me/'))
 */
export async function dados<T>(
  promessa: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await promessa
  if (!response.ok) throw new ErroApi(response.status, error)
  return data as T
}

/** Garante o cookie csrftoken antes do primeiro POST (login). */
export async function garantirCsrf() {
  if (!lerCookie('csrftoken')) await api.GET('/api/v1/auth/csrf/')
}

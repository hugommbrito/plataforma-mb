import { History, LayoutDashboard, type LucideIcon, Wrench } from 'lucide-react'
import type { Usuario } from '@/api/consultas'

export interface ItemNavegacao {
  titulo: string
  icone: LucideIcon
  /** Rota da SPA, ou URL externa (abre fora da SPA) quando `externo`. */
  rota: string
  externo?: boolean
  visivel?: (me: Usuario) => boolean
}

export interface SecaoNavegacao {
  titulo: string
  itens: ItemNavegacao[]
}

export const podeVerAcessos = (me: Usuario) => me.papel === 'Superusuário' || me.papel === 'Gestor'

// Cada entrega acrescenta aqui os módulos que ficam prontos (Imóveis, Pessoas, Contratos…).
export const NAVEGACAO: SecaoNavegacao[] = [
  {
    titulo: 'Visão geral',
    itens: [{ titulo: 'Dashboard', icone: LayoutDashboard, rota: '/' }],
  },
  {
    titulo: 'Administração',
    itens: [
      { titulo: 'Registro de acessos', icone: History, rota: '/acessos', visivel: podeVerAcessos },
      {
        titulo: 'Admin Django',
        icone: Wrench,
        rota: '/admin/',
        externo: true,
        visivel: (me) => me.is_superuser,
      },
    ],
  },
]

export function navegacaoVisivel(me: Usuario): SecaoNavegacao[] {
  return NAVEGACAO.map((secao) => ({
    ...secao,
    itens: secao.itens.filter((item) => !item.visivel || item.visivel(me)),
  })).filter((secao) => secao.itens.length > 0)
}

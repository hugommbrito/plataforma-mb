import { cn } from '@/lib/utils'

export type Tom = 'sucesso' | 'alerta' | 'perigo' | 'info' | 'neutro' | 'primario'

const TONS: Record<Tom, string> = {
  sucesso: 'bg-sucesso-fundo text-sucesso',
  alerta: 'bg-alerta-fundo text-alerta',
  perigo: 'bg-perigo-fundo text-perigo',
  info: 'bg-info-fundo text-info',
  neutro: 'bg-neutro-fundo text-neutro',
  primario: 'bg-accent text-accent-foreground',
}

/** Selo de status. Sempre com texto: a cor nunca é a única informação. */
export function Selo({
  tom = 'neutro',
  children,
  className,
}: {
  tom?: Tom
  children: React.ReactNode
  className?: string
}) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium whitespace-nowrap',
        TONS[tom],
        className,
      )}
    >
      {children}
    </span>
  )
}

/** Situação do imóvel (Imovel.Status) → tom. */
export const TOM_STATUS_IMOVEL: Record<string, Tom> = {
  AL: 'sucesso',
  DI: 'info',
  RE: 'alerta',
  IN: 'perigo',
  GT: 'neutro',
  VE: 'neutro',
  VD: 'neutro',
}

/** Cor da situação do imóvel nos gráficos e no mapa (mesmas do dashboard do admin). */
export function corStatusImovel(codigo: string) {
  return `var(--status-${codigo.toLowerCase()}, var(--chart-1))`
}

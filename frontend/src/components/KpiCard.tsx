import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'

export function KpiCard({
  titulo,
  valor,
  detalhe,
  icone: Icone,
  carregando,
}: {
  titulo: string
  valor: ReactNode
  detalhe?: ReactNode
  icone?: LucideIcon
  carregando?: boolean
}) {
  return (
    <Card className="gap-1 px-5 py-4">
      <div className="flex items-center justify-between gap-2 text-sm text-muted-foreground">
        <span>{titulo}</span>
        {Icone && <Icone className="size-4" aria-hidden />}
      </div>
      {carregando ? (
        <Skeleton className="mt-1 h-7 w-28" />
      ) : (
        <div className="tabular text-2xl font-semibold tracking-tight">{valor}</div>
      )}
      {detalhe && !carregando && <div className="text-xs text-muted-foreground">{detalhe}</div>}
    </Card>
  )
}

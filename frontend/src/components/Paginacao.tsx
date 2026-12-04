import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'

/** Paginação das listas paginadas no servidor (50 por página). */
export function Paginacao({
  pagina,
  total,
  porPagina = 50,
  aoMudar,
}: {
  pagina: number
  total: number
  porPagina?: number
  aoMudar: (pagina: number) => void
}) {
  const paginas = Math.max(1, Math.ceil(total / porPagina))
  if (paginas <= 1) return null
  return (
    <nav aria-label="Paginação" className="no-print flex items-center justify-end gap-2 text-sm">
      <span className="text-muted-foreground">
        Página {pagina} de {paginas}
      </span>
      <Button
        variant="outline"
        size="icon-sm"
        onClick={() => aoMudar(pagina - 1)}
        disabled={pagina <= 1}
        aria-label="Página anterior"
      >
        <ChevronLeft />
      </Button>
      <Button
        variant="outline"
        size="icon-sm"
        onClick={() => aoMudar(pagina + 1)}
        disabled={pagina >= paginas}
        aria-label="Próxima página"
      >
        <ChevronRight />
      </Button>
    </nav>
  )
}

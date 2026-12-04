import { type ErrorComponentProps, Link } from '@tanstack/react-router'
import { FileQuestion, TriangleAlert } from 'lucide-react'
import { EmptyState } from '@/components/EmptyState'
import { Button } from '@/components/ui/button'

export function PaginaNaoEncontrada() {
  return (
    <div className="flex min-h-[60dvh] items-center justify-center">
      <EmptyState
        icone={FileQuestion}
        titulo="Página não encontrada"
        descricao="O endereço pode estar errado ou a página ainda não existe na nova interface."
        acao={
          <Button asChild variant="outline">
            <Link to="/">Ir para o dashboard</Link>
          </Button>
        }
      />
    </div>
  )
}

export function PaginaErro({ error, reset }: ErrorComponentProps) {
  return (
    <div className="flex min-h-[60dvh] items-center justify-center">
      <EmptyState
        icone={TriangleAlert}
        titulo="Algo deu errado"
        descricao={(error instanceof Error && error.message) || 'Erro inesperado ao carregar a página.'}
        acao={
          <Button variant="outline" onClick={reset}>
            Tentar de novo
          </Button>
        }
      />
    </div>
  )
}

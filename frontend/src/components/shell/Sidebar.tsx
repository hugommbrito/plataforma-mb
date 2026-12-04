import { Link } from '@tanstack/react-router'
import { ExternalLink, House } from 'lucide-react'
import type { Usuario } from '@/api/consultas'
import { cn } from '@/lib/utils'
import { navegacaoVisivel } from '@/navegacao'

export function Marca() {
  return (
    <Link to="/" className="flex items-center gap-2 rounded-md px-2 py-1 font-semibold tracking-tight">
      <span className="flex size-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
        <House className="size-4" aria-hidden />
      </span>
      Plataforma MB
    </Link>
  )
}

export function Sidebar({ me, aoNavegar }: { me: Usuario; aoNavegar?: () => void }) {
  const classeItem =
    'flex items-center gap-2.5 rounded-md px-2.5 py-1.5 text-sm text-sidebar-foreground/80 transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none'
  return (
    <nav aria-label="Principal" className="flex flex-col gap-5 px-3 py-4">
      {navegacaoVisivel(me).map((secao) => (
        <div key={secao.titulo}>
          <p className="mb-1 px-2.5 text-xs font-medium tracking-wide text-muted-foreground uppercase">
            {secao.titulo}
          </p>
          <ul className="flex flex-col gap-0.5">
            {secao.itens.map((item) => (
              <li key={item.rota}>
                {item.externo ? (
                  <a href={item.rota} className={classeItem} onClick={aoNavegar}>
                    <item.icone className="size-4" aria-hidden />
                    {item.titulo}
                    <ExternalLink
                      className="ml-auto size-3.5 opacity-60"
                      aria-label="(abre fora da plataforma)"
                    />
                  </a>
                ) : (
                  <Link
                    to={item.rota}
                    onClick={aoNavegar}
                    activeOptions={{ exact: item.rota === '/' }}
                    className={classeItem}
                    activeProps={{
                      className: cn('bg-sidebar-accent font-medium text-sidebar-accent-foreground'),
                      'aria-current': 'page',
                    }}
                  >
                    <item.icone className="size-4" aria-hidden />
                    {item.titulo}
                  </Link>
                )}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  )
}

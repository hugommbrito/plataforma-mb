import { useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from '@tanstack/react-router'
import { Eye, EyeOff, LogOut, Menu, Monitor, Moon, Sun, UserRound } from 'lucide-react'
import { api } from '@/api/client'
import type { Usuario } from '@/api/consultas'
import { Selo, type Tom } from '@/components/Selo'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { usePrivacidade } from '@/lib/privacidade'
import { type PreferenciaTema, useTema } from '@/lib/tema'
import { BotaoBusca } from './BuscaGlobal'

const TOM_AMBIENTE: Record<Usuario['ambiente']['tom'], Tom> = {
  danger: 'perigo',
  info: 'info',
  success: 'sucesso',
}

export function BarraSuperior({
  me,
  aoAbrirMenu,
  aoAbrirBusca,
}: {
  me: Usuario
  aoAbrirMenu: () => void
  aoAbrirBusca: () => void
}) {
  const privacidade = usePrivacidade()
  const tema = useTema()
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  async function sair() {
    await api.POST('/api/v1/auth/logout/')
    queryClient.clear()
    navigate({ to: '/login' })
  }

  return (
    <header className="no-print sticky top-0 z-20 flex h-14 items-center gap-2 border-b bg-background/90 px-4 backdrop-blur supports-[backdrop-filter]:bg-background/70">
      <Button variant="ghost" size="icon" className="lg:hidden" onClick={aoAbrirMenu} aria-label="Abrir menu">
        <Menu />
      </Button>
      <BotaoBusca aoAbrir={aoAbrirBusca} />
      <div className="ml-auto flex items-center gap-1">
        {/* Produção não ganha selo: o aviso é para não confundir dev/local com o real */}
        {me.ambiente.nome !== 'Produção' && (
          <Selo tom={TOM_AMBIENTE[me.ambiente.tom]} className="mr-1 hidden sm:inline-flex">
            {me.ambiente.nome}
          </Selo>
        )}
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="icon"
              onClick={privacidade.alternar}
              aria-pressed={privacidade.oculto}
              aria-label={privacidade.oculto ? 'Mostrar valores' : 'Ocultar valores'}
            >
              {privacidade.oculto ? <EyeOff /> : <Eye />}
            </Button>
          </TooltipTrigger>
          <TooltipContent>
            {privacidade.oculto ? 'Mostrar valores' : 'Ocultar valores (modo privacidade)'}
          </TooltipContent>
        </Tooltip>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" aria-label="Tema">
              {tema.escuro ? <Moon /> : <Sun />}
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuLabel>Tema</DropdownMenuLabel>
            <DropdownMenuRadioGroup
              value={tema.preferencia}
              onValueChange={(v) => tema.definir(v as PreferenciaTema)}
            >
              <DropdownMenuRadioItem value="sistema">
                <Monitor /> Do sistema
              </DropdownMenuRadioItem>
              <DropdownMenuRadioItem value="claro">
                <Sun /> Claro
              </DropdownMenuRadioItem>
              <DropdownMenuRadioItem value="escuro">
                <Moon /> Escuro
              </DropdownMenuRadioItem>
            </DropdownMenuRadioGroup>
          </DropdownMenuContent>
        </DropdownMenu>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="gap-2 px-2" aria-label="Menu do usuário">
              <span className="flex size-7 items-center justify-center rounded-full bg-accent text-xs font-semibold text-accent-foreground">
                {me.nome.slice(0, 1).toUpperCase()}
              </span>
              <span className="hidden max-w-32 truncate text-sm md:inline">{me.nome}</span>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel className="font-normal">
              <p className="truncate font-medium">{me.nome}</p>
              <p className="text-xs text-muted-foreground">{me.papel}</p>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem asChild>
              <Link to="/conta">
                <UserRound /> Minha conta
              </Link>
            </DropdownMenuItem>
            <DropdownMenuItem onSelect={sair}>
              <LogOut /> Sair
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  )
}

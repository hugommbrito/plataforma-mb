import { useQuery } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { Building2, EyeOff, FileText, Moon, ScrollText, Search, Sun, User } from 'lucide-react'
import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import { consultas, type ResultadoBusca, type Usuario } from '@/api/consultas'
import { Button } from '@/components/ui/button'
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from '@/components/ui/command'
import { usePrivacidade } from '@/lib/privacidade'
import { useTema } from '@/lib/tema'
import { normalizar } from '@/lib/texto'
import { navegacaoVisivel } from '@/navegacao'

const GRUPOS: { tipo: ResultadoBusca['tipo']; titulo: string; icone: typeof User }[] = [
  { tipo: 'pessoa', titulo: 'Pessoas', icone: User },
  { tipo: 'imovel', titulo: 'Imóveis', icone: Building2 },
  { tipo: 'contrato', titulo: 'Contratos', icone: ScrollText },
  { tipo: 'documento', titulo: 'Documentos', icone: FileText },
]

/** Rota da ficha na SPA. Cada entrega que cria uma ficha passa a devolvê-la aqui. */
function rotaDaFicha(_resultado: ResultadoBusca): string | null {
  return null
}

function useAtraso<T>(valor: T, ms: number) {
  const [atrasado, setAtrasado] = useState(valor)
  useEffect(() => {
    const t = setTimeout(() => setAtrasado(valor), ms)
    return () => clearTimeout(t)
  }, [valor, ms])
  return atrasado
}

export function BotaoBusca({ aoAbrir }: { aoAbrir: () => void }) {
  const mac = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform)
  return (
    <Button
      variant="outline"
      onClick={aoAbrir}
      className="h-9 w-9 justify-start gap-2 px-0 text-muted-foreground sm:w-64 sm:px-3"
      aria-label="Buscar"
    >
      <Search className="mx-auto sm:mx-0" />
      <span className="hidden sm:inline">Buscar…</span>
      <kbd className="ml-auto hidden rounded border bg-muted px-1.5 font-sans text-[11px] sm:inline">
        {mac ? '⌘' : 'Ctrl'} K
      </kbd>
    </Button>
  )
}

export function BuscaGlobal({
  me,
  aberto,
  setAberto,
}: {
  me: Usuario
  aberto: boolean
  setAberto: (v: boolean) => void
}) {
  const [termo, setTermo] = useState('')
  const q = useAtraso(termo.trim(), 200)
  const navigate = useNavigate()
  const tema = useTema()
  const privacidade = usePrivacidade()
  const { data: resultados = [], isFetching } = useQuery({
    ...consultas.busca(q),
    enabled: aberto && q.length >= 2,
  })

  useEffect(() => {
    function aoTeclar(e: KeyboardEvent) {
      if (e.key.toLowerCase() === 'k' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        setAberto(!aberto)
      }
    }
    document.addEventListener('keydown', aoTeclar)
    return () => document.removeEventListener('keydown', aoTeclar)
  }, [aberto, setAberto])

  function fechar() {
    setAberto(false)
    setTermo('')
  }

  function abrirResultado(r: ResultadoBusca) {
    const rota = rotaDaFicha(r)
    fechar()
    if (rota) navigate({ to: rota })
    else if (r.admin_url) window.location.assign(r.admin_url)
    else toast.info('Esta ficha ainda não está disponível na nova interface.')
  }

  const paginas = navegacaoVisivel(me)
    .flatMap((s) => s.itens)
    .filter((item) => !termo || normalizar(item.titulo).includes(normalizar(termo)))

  return (
    <CommandDialog
      open={aberto}
      onOpenChange={(v) => (v ? setAberto(true) : fechar())}
      title="Buscar"
      description="Pessoas, imóveis, contratos, documentos e páginas"
      shouldFilter={false}
    >
      <CommandInput
        value={termo}
        onValueChange={setTermo}
        placeholder="Nome, CPF/CNPJ, endereço, matrícula…"
      />
      <CommandList>
        <CommandEmpty>
          {q.length < 2 ? 'Digite ao menos 2 letras.' : isFetching ? 'Buscando…' : 'Nada encontrado.'}
        </CommandEmpty>
        {GRUPOS.map(({ tipo, titulo, icone: Icone }) => {
          const doGrupo = resultados.filter((r) => r.tipo === tipo)
          if (!doGrupo.length) return null
          return (
            <CommandGroup key={tipo} heading={titulo}>
              {doGrupo.map((r) => (
                <CommandItem
                  key={`${r.tipo}-${r.id}`}
                  value={`${r.tipo}-${r.id}`}
                  onSelect={() => abrirResultado(r)}
                >
                  <Icone aria-hidden />
                  <div className="flex min-w-0 flex-col">
                    <span className="truncate">{r.titulo}</span>
                    {r.subtitulo && (
                      <span className="truncate text-xs text-muted-foreground">{r.subtitulo}</span>
                    )}
                  </div>
                </CommandItem>
              ))}
            </CommandGroup>
          )
        })}
        {paginas.length > 0 && (
          <>
            {resultados.length > 0 && <CommandSeparator />}
            <CommandGroup heading="Páginas">
              {paginas.map((item) => (
                <CommandItem
                  key={item.rota}
                  value={`pagina-${item.rota}`}
                  onSelect={() => {
                    fechar()
                    if (item.externo) window.location.assign(item.rota)
                    else navigate({ to: item.rota })
                  }}
                >
                  <item.icone aria-hidden />
                  {item.titulo}
                </CommandItem>
              ))}
            </CommandGroup>
          </>
        )}
        {!termo && (
          <CommandGroup heading="Ações">
            <CommandItem value="acao-tema" onSelect={() => tema.definir(tema.escuro ? 'claro' : 'escuro')}>
              {tema.escuro ? <Sun aria-hidden /> : <Moon aria-hidden />}
              {tema.escuro ? 'Usar tema claro' : 'Usar tema escuro'}
            </CommandItem>
            <CommandItem value="acao-privacidade" onSelect={privacidade.alternar}>
              <EyeOff aria-hidden />
              {privacidade.oculto ? 'Mostrar valores' : 'Ocultar valores (modo privacidade)'}
            </CommandItem>
          </CommandGroup>
        )}
      </CommandList>
    </CommandDialog>
  )
}

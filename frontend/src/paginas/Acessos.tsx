import { useQuery } from '@tanstack/react-query'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { createColumnHelper } from '@tanstack/react-table'
import { X } from 'lucide-react'
import { type AcaoAcesso, consultas, type RegistroAcesso } from '@/api/consultas'
import { DataTable } from '@/components/DataTable'
import { PageHeader } from '@/components/PageHeader'
import { Paginacao } from '@/components/Paginacao'
import { Selo, type Tom } from '@/components/Selo'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { formatarDataHora } from '@/lib/formatos'
import { useTitulo } from '@/lib/titulo'

const ACOES: { valor: AcaoAcesso; label: string; tom: Tom }[] = [
  { valor: 'LOGIN', label: 'Login', tom: 'sucesso' },
  { valor: 'LOGIN_FALHOU', label: 'Login recusado', tom: 'perigo' },
  { valor: 'LOGOUT', label: 'Logout', tom: 'neutro' },
  { valor: 'VISUALIZACAO', label: 'Visualização', tom: 'info' },
  { valor: 'DOWNLOAD', label: 'Download', tom: 'primario' },
  { valor: 'EXPORTACAO', label: 'Exportação', tom: 'alerta' },
]
const TOM_POR_ACAO = Object.fromEntries(ACOES.map((a) => [a.valor, a.tom])) as Record<AcaoAcesso, Tom>
const TODAS = 'todas'

const coluna = createColumnHelper<RegistroAcesso>()
const COLUNAS = [
  coluna.accessor('momento', {
    header: 'Quando',
    cell: (c) => <span className="tabular whitespace-nowrap">{formatarDataHora(c.getValue())}</span>,
    enableSorting: false,
  }),
  coluna.accessor('usuario', {
    header: 'Usuário',
    cell: (c) => c.getValue() ?? <span className="text-muted-foreground">—</span>,
    enableSorting: false,
  }),
  coluna.accessor('acao', {
    header: 'Ação',
    cell: (c) => <Selo tom={TOM_POR_ACAO[c.getValue()]}>{c.row.original.acao_label}</Selo>,
    enableSorting: false,
  }),
  coluna.accessor((r) => [r.alvo_repr, r.detalhe].filter(Boolean).join(' · '), {
    id: 'detalhe',
    header: 'Detalhe',
    cell: (c) => <span className="text-muted-foreground">{c.getValue() || '—'}</span>,
    enableSorting: false,
  }),
  coluna.accessor('ip', {
    header: 'IP',
    cell: (c) => <span className="tabular text-xs text-muted-foreground">{c.getValue() ?? '—'}</span>,
    enableSorting: false,
  }),
]

export function PaginaAcessos() {
  useTitulo('Registro de acessos')
  const busca = useSearch({ from: '/autenticado/acessos' })
  const navigate = useNavigate({ from: '/acessos' })
  const pagina = busca.pagina ?? 1
  const filtros = {
    page: pagina,
    acao: busca.acao as AcaoAcesso | undefined,
    usuario: busca.usuario,
    de: busca.de,
    ate: busca.ate,
  }
  const { data, isPending } = useQuery(consultas.acessos(filtros))
  const filtrando = Boolean(busca.acao || busca.usuario || busca.de || busca.ate)

  // Filtros ficam na URL: dá para voltar, recarregar e compartilhar o link.
  function filtrar(mudanca: Partial<typeof busca>) {
    navigate({ search: (atual) => ({ ...atual, ...mudanca, pagina: undefined }) })
  }

  return (
    <>
      <PageHeader titulo="Registro de acessos" descricao="Logins, fichas abertas, downloads e exportações." />

      <div className="no-print mb-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-[12rem_12rem_10rem_10rem_auto] lg:items-end">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filtro-acao">Ação</Label>
          <Select
            value={busca.acao ?? TODAS}
            onValueChange={(v) => filtrar({ acao: v === TODAS ? undefined : v })}
          >
            <SelectTrigger id="filtro-acao" className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={TODAS}>Todas</SelectItem>
              {ACOES.map((a) => (
                <SelectItem key={a.valor} value={a.valor}>
                  {a.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filtro-usuario">Usuário</Label>
          <Input
            id="filtro-usuario"
            defaultValue={busca.usuario}
            placeholder="username exato"
            onBlur={(e) => filtrar({ usuario: e.target.value.trim() || undefined })}
            onKeyDown={(e) => {
              if (e.key === 'Enter') filtrar({ usuario: e.currentTarget.value.trim() || undefined })
            }}
          />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filtro-de">De</Label>
          <Input
            id="filtro-de"
            type="date"
            value={busca.de ?? ''}
            onChange={(e) => filtrar({ de: e.target.value || undefined })}
          />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filtro-ate">Até</Label>
          <Input
            id="filtro-ate"
            type="date"
            value={busca.ate ?? ''}
            onChange={(e) => filtrar({ ate: e.target.value || undefined })}
          />
        </div>
        {filtrando && (
          <Button variant="ghost" className="justify-self-start" onClick={() => navigate({ search: {} })}>
            <X /> Limpar filtros
          </Button>
        )}
      </div>

      <DataTable
        colunas={COLUNAS}
        dados={data?.results}
        carregando={isPending}
        vazio={{ titulo: filtrando ? 'Nenhum acesso com esses filtros' : 'Nenhum acesso registrado ainda' }}
      />
      {data && (
        <div className="mt-3">
          <Paginacao
            pagina={pagina}
            total={data.count}
            aoMudar={(p) => navigate({ search: (atual) => ({ ...atual, pagina: p }) })}
          />
        </div>
      )}
    </>
  )
}

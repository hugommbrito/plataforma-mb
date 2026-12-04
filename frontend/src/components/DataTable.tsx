import {
  type Column,
  type ColumnDef,
  type FilterFn,
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getSortedRowModel,
  type RowData,
  type SortingState,
  useReactTable,
  type VisibilityState,
} from '@tanstack/react-table'
import { ArrowDown, ArrowUp, ArrowUpDown, Columns3, Download, SearchX } from 'lucide-react'
import { type ReactNode, useMemo, useState } from 'react'
import { toast } from 'sonner'
import { EmptyState } from '@/components/EmptyState'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { type ColunaExportacao, exportarXlsx, type TipoColunaExportacao } from '@/lib/exportar'
import { normalizar } from '@/lib/texto'
import { cn } from '@/lib/utils'

declare module '@tanstack/react-table' {
  interface ColumnMeta<TData extends RowData, TValue> {
    /** Alinha à direita (números) e usa algarismos tabulares. */
    numerica?: boolean
    /** Conteúdo do rodapé, calculado sobre as linhas visíveis (após filtro). Ex.: totais. */
    rodape?: (linhas: TData[]) => ReactNode
    /** Como a coluna vai para o .xlsx. Sem isto, a coluna não é exportada. */
    exportar?: { tipo?: TipoColunaExportacao; valor: (linha: TData) => unknown; largura?: number }
    /** Texto usado pela busca da tabela (padrão: o valor da coluna). */
    textoBusca?: (linha: TData) => string
    /** Nome da coluna no seletor de colunas e na exportação, quando o header não é texto. */
    titulo?: string
  }
}

// Busca sem acento e sem diferenciar maiúsculas, em todas as colunas com textoBusca ou valor textual.
const buscaGlobal: FilterFn<unknown> = (linha, colunaId, termo: string) => {
  const meta = linha.getAllCells().find((c) => c.column.id === colunaId)?.column.columnDef.meta
  const texto = meta?.textoBusca ? meta.textoBusca(linha.original) : String(linha.getValue(colunaId) ?? '')
  return normalizar(texto).includes(normalizar(termo))
}

interface Props<T> {
  // biome-ignore lint/suspicious/noExplicitAny: colunas com tipos de valor diferentes (padrão do TanStack Table)
  colunas: ColumnDef<T, any>[]
  dados: T[] | undefined
  carregando?: boolean
  /** Mostra a busca da tabela (filtro no navegador). */
  busca?: boolean | string
  ordenacaoInicial?: SortingState
  colunasOcultas?: VisibilityState
  aoClicarLinha?: (linha: T) => void
  /** Exportação .xlsx das linhas filtradas. `tela` vai para o registro de acessos. */
  exportacao?: { tela: string; arquivo: string }
  acoes?: ReactNode
  vazio?: { titulo: string; descricao?: ReactNode; acao?: ReactNode }
  className?: string
}

export function DataTable<T>({
  colunas,
  dados,
  carregando,
  busca,
  ordenacaoInicial = [],
  colunasOcultas = {},
  aoClicarLinha,
  exportacao,
  acoes,
  vazio,
  className,
}: Props<T>) {
  const [ordenacao, setOrdenacao] = useState<SortingState>(ordenacaoInicial)
  const [termo, setTermo] = useState('')
  const [visibilidade, setVisibilidade] = useState<VisibilityState>(colunasOcultas)
  const [exportando, setExportando] = useState(false)
  const linhasVazias = useMemo(() => [] as T[], [])

  const tabela = useReactTable({
    data: dados ?? linhasVazias,
    columns: colunas,
    state: { sorting: ordenacao, globalFilter: termo, columnVisibility: visibilidade },
    onSortingChange: setOrdenacao,
    onGlobalFilterChange: setTermo,
    onColumnVisibilityChange: setVisibilidade,
    globalFilterFn: buscaGlobal as FilterFn<T>,
    getColumnCanGlobalFilter: () => true,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  })

  const linhas = tabela.getRowModel().rows
  const visiveis = linhas.map((l) => l.original)
  const temRodape = tabela.getVisibleLeafColumns().some((c) => c.columnDef.meta?.rodape)
  const tituloDa = (coluna: Column<T, unknown>) =>
    coluna.columnDef.meta?.titulo ??
    (typeof coluna.columnDef.header === 'string' ? coluna.columnDef.header : coluna.id)

  async function exportar() {
    if (!exportacao) return
    const colunasExportadas: ColunaExportacao<T>[] = tabela.getVisibleLeafColumns().flatMap((c) => {
      const exportar = c.columnDef.meta?.exportar
      return exportar ? [{ titulo: tituloDa(c), ...exportar }] : []
    })
    setExportando(true)
    try {
      await exportarXlsx({ ...exportacao, colunas: colunasExportadas, linhas: visiveis })
    } catch {
      toast.error('Não foi possível gerar o arquivo.')
    } finally {
      setExportando(false)
    }
  }

  return (
    <div className={cn('flex flex-col gap-3', className)}>
      {(busca || exportacao || acoes) && (
        <div className="no-print flex flex-wrap items-center gap-2">
          {busca && (
            <Input
              type="search"
              value={termo}
              onChange={(e) => setTermo(e.target.value)}
              placeholder={typeof busca === 'string' ? busca : 'Filtrar…'}
              aria-label="Filtrar tabela"
              className="h-9 w-full sm:w-72"
            />
          )}
          <div className="ml-auto flex items-center gap-2">
            {acoes}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm" aria-label="Escolher colunas">
                  <Columns3 />
                  <span className="hidden sm:inline">Colunas</span>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuLabel>Colunas visíveis</DropdownMenuLabel>
                <DropdownMenuSeparator />
                {tabela
                  .getAllLeafColumns()
                  .filter((c) => c.getCanHide())
                  .map((c) => (
                    <DropdownMenuCheckboxItem
                      key={c.id}
                      checked={c.getIsVisible()}
                      onCheckedChange={(v) => c.toggleVisibility(Boolean(v))}
                      onSelect={(e) => e.preventDefault()}
                    >
                      {tituloDa(c)}
                    </DropdownMenuCheckboxItem>
                  ))}
              </DropdownMenuContent>
            </DropdownMenu>
            {exportacao && (
              <Button
                variant="outline"
                size="sm"
                onClick={exportar}
                disabled={exportando || !visiveis.length}
              >
                <Download />
                <span className="hidden sm:inline">{exportando ? 'Gerando…' : 'Exportar'}</span>
              </Button>
            )}
          </div>
        </div>
      )}

      <div className="relative max-h-[calc(100dvh-14rem)] overflow-auto rounded-lg border bg-card">
        <table className="w-full caption-bottom text-sm">
          <thead className="sticky top-0 z-10 bg-muted/80 backdrop-blur supports-[backdrop-filter]:bg-muted/60">
            {tabela.getHeaderGroups().map((grupo) => (
              <tr key={grupo.id} className="border-b">
                {grupo.headers.map((h) => {
                  const ordenavel = h.column.getCanSort()
                  const direcao = h.column.getIsSorted()
                  const numerica = h.column.columnDef.meta?.numerica
                  return (
                    <th
                      key={h.id}
                      scope="col"
                      aria-sort={
                        direcao === 'asc' ? 'ascending' : direcao === 'desc' ? 'descending' : undefined
                      }
                      className={cn(
                        'h-10 px-3 text-left align-middle text-xs font-medium whitespace-nowrap text-muted-foreground',
                        numerica && 'text-right',
                      )}
                    >
                      {h.isPlaceholder ? null : ordenavel ? (
                        <button
                          type="button"
                          onClick={h.column.getToggleSortingHandler()}
                          className={cn(
                            'inline-flex cursor-pointer items-center gap-1 rounded-sm transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
                            numerica && 'flex-row-reverse',
                          )}
                        >
                          {flexRender(h.column.columnDef.header, h.getContext())}
                          {direcao === 'asc' ? (
                            <ArrowUp className="size-3.5" aria-hidden />
                          ) : direcao === 'desc' ? (
                            <ArrowDown className="size-3.5" aria-hidden />
                          ) : (
                            <ArrowUpDown className="size-3.5 opacity-40" aria-hidden />
                          )}
                        </button>
                      ) : (
                        flexRender(h.column.columnDef.header, h.getContext())
                      )}
                    </th>
                  )
                })}
              </tr>
            ))}
          </thead>
          <tbody>
            {carregando && !dados
              ? Array.from({ length: 6 }, (_, i) => (
                  // biome-ignore lint/suspicious/noArrayIndexKey: linhas de esqueleto não têm identidade
                  <tr key={i} className="border-b last:border-0">
                    {tabela.getVisibleLeafColumns().map((c) => (
                      <td key={c.id} className="px-3 py-2.5">
                        <Skeleton className="h-4 w-full max-w-40" />
                      </td>
                    ))}
                  </tr>
                ))
              : linhas.map((linha) => (
                  <tr
                    key={linha.id}
                    onClick={aoClicarLinha ? () => aoClicarLinha(linha.original) : undefined}
                    onKeyDown={
                      aoClicarLinha
                        ? (e) => {
                            if (e.key === 'Enter') aoClicarLinha(linha.original)
                          }
                        : undefined
                    }
                    tabIndex={aoClicarLinha ? 0 : undefined}
                    className={cn(
                      'border-b transition-colors last:border-0',
                      aoClicarLinha &&
                        'cursor-pointer hover:bg-muted/50 focus-visible:bg-muted/50 focus-visible:outline-none',
                    )}
                  >
                    {linha.getVisibleCells().map((celula) => (
                      <td
                        key={celula.id}
                        className={cn(
                          'px-3 py-2 align-middle',
                          celula.column.columnDef.meta?.numerica && 'tabular text-right whitespace-nowrap',
                        )}
                      >
                        {flexRender(celula.column.columnDef.cell, celula.getContext())}
                      </td>
                    ))}
                  </tr>
                ))}
          </tbody>
          {temRodape && linhas.length > 0 && (
            <tfoot className="sticky bottom-0 border-t bg-muted/80 font-medium backdrop-blur supports-[backdrop-filter]:bg-muted/60">
              <tr>
                {tabela.getVisibleLeafColumns().map((c) => (
                  <td
                    key={c.id}
                    className={cn(
                      'px-3 py-2',
                      c.columnDef.meta?.numerica && 'tabular text-right whitespace-nowrap',
                    )}
                  >
                    {c.columnDef.meta?.rodape?.(visiveis)}
                  </td>
                ))}
              </tr>
            </tfoot>
          )}
        </table>
        {!carregando && linhas.length === 0 && (
          <EmptyState
            icone={SearchX}
            titulo={termo ? 'Nada encontrado com esse filtro' : (vazio?.titulo ?? 'Nenhum registro')}
            descricao={termo ? 'Tente outro termo ou limpe o filtro.' : vazio?.descricao}
            acao={
              termo ? (
                <Button variant="outline" size="sm" onClick={() => setTermo('')}>
                  Limpar filtro
                </Button>
              ) : (
                vazio?.acao
              )
            }
          />
        )}
      </div>
      {dados && dados.length > 0 && (
        <p className="text-xs text-muted-foreground" aria-live="polite">
          {linhas.length === dados.length
            ? `${dados.length.toLocaleString('pt-BR')} registros`
            : `${linhas.length.toLocaleString('pt-BR')} de ${dados.length.toLocaleString('pt-BR')} registros`}
        </p>
      )}
    </div>
  )
}

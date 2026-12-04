import { api } from '@/api/client'

// Exportação .xlsx gerada no navegador. A biblioteca só é baixada quando alguém exporta.

export type TipoColunaExportacao = 'texto' | 'numero' | 'moeda' | 'percentual' | 'data'

export interface ColunaExportacao<T> {
  titulo: string
  tipo?: TipoColunaExportacao
  valor: (linha: T) => unknown
  largura?: number
}

const FORMATOS: Partial<Record<TipoColunaExportacao, string>> = {
  numero: '#,##0.##',
  moeda: '#,##0.00', // o Excel em pt-BR mostra 1.234,50
  percentual: '0.00%',
  data: 'dd/mm/yyyy',
}

/** Converte o valor da API para a célula: números como número (somáveis no Excel), datas como data. */
export function celula(valor: unknown, tipo: TipoColunaExportacao = 'texto') {
  if (valor === null || valor === undefined || valor === '') return null
  if (tipo === 'data') {
    const [ano, mes, dia] = String(valor).slice(0, 10).split('-').map(Number)
    if (!ano || !mes || !dia) return String(valor)
    return { value: new Date(ano, mes - 1, dia), type: Date, format: FORMATOS.data }
  }
  if (tipo === 'numero' || tipo === 'moeda' || tipo === 'percentual') {
    const n = Number(valor)
    return Number.isFinite(n) ? { value: n, type: Number, format: FORMATOS[tipo] } : String(valor)
  }
  return String(valor)
}

export async function exportarXlsx<T>({
  tela,
  arquivo,
  colunas,
  linhas,
}: {
  tela: string
  arquivo: string
  colunas: ColunaExportacao<T>[]
  linhas: T[]
}) {
  const { default: writeExcelFile } = await import('write-excel-file/browser')
  const dados = [
    colunas.map((c) => ({ value: c.titulo, fontWeight: 'bold' as const })),
    ...linhas.map((linha) => colunas.map((c) => celula(c.valor(linha), c.tipo))),
  ]
  const hoje = new Date().toLocaleDateString('sv-SE') // AAAA-MM-DD no fuso do navegador
  // biome-ignore lint/suspicious/noExplicitAny: o tipo de célula da biblioteca é uma união extensa
  await writeExcelFile(dados as any, {
    columns: colunas.map((c) => ({ width: c.largura ?? (c.tipo === 'texto' || !c.tipo ? 28 : 16) })),
    stickyRowsCount: 1,
  }).toFile(`${arquivo} ${hoje}.xlsx`)

  // Fica no registro de acessos; se falhar, o arquivo já foi gerado e não vale travar o usuário.
  api.POST('/api/v1/acessos/exportacao/', { body: { tela, linhas: linhas.length } }).catch(() => {})
}

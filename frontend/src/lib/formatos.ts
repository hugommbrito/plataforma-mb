// Formatos pt-BR. Decimais chegam da API como string ("1234.50") para não perder precisão.

type Numerico = string | number | null | undefined

export const VALOR_OCULTO = '••••'

function numero(valor: Numerico): number | null {
  if (valor === null || valor === undefined || valor === '') return null
  const n = typeof valor === 'number' ? valor : Number(valor)
  return Number.isFinite(n) ? n : null
}

const moeda = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const moedaCompacta = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
  notation: 'compact',
  maximumFractionDigits: 1,
})

/** 1234.5 → "R$ 1.234,50"; null → "—" */
export function formatarMoeda(valor: Numerico, { compacto = false } = {}): string {
  const n = numero(valor)
  if (n === null) return '—'
  // Intl usa espaço não separável entre "R$" e o número; normalizamos para espaço comum.
  return (compacto ? moedaCompacta : moeda).format(n).replace(/ /g, ' ')
}

/** 0.75 → "75,00%"; aceita casas decimais */
export function formatarPercentual(valor: Numerico, casas = 2): string {
  const n = numero(valor)
  if (n === null) return '—'
  return `${(n * 100).toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })}%`
}

export function formatarNumero(valor: Numerico, casas = 0): string {
  const n = numero(valor)
  if (n === null) return '—'
  return n.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })
}

/**
 * "2026-03-10" → "10/03/2026". Datas da API são datas puras (sem hora): nunca passam por Date,
 * que as interpretaria como meia-noite UTC e mostraria o dia anterior no Brasil.
 */
export function formatarData(valor: string | null | undefined): string {
  if (!valor) return '—'
  const [ano, mes, dia] = valor.slice(0, 10).split('-')
  return dia && mes && ano ? `${dia}/${mes}/${ano}` : valor
}

/** Timestamp ISO (com fuso) → "10/03/2026 14:05" no horário de Brasília. */
export function formatarDataHora(valor: string | null | undefined): string {
  if (!valor) return '—'
  return new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'short',
    timeStyle: 'short',
    timeZone: 'America/Sao_Paulo',
  }).format(new Date(valor))
}

/** Máscara progressiva de CPF (11 dígitos) ou CNPJ (14), como em pessoas/static/.../cpf_cnpj_mask.js */
export function formatarCpfCnpj(bruto: string | null | undefined): string {
  const d = (bruto ?? '').replace(/\D/g, '').slice(0, 14)
  if (d.length <= 11) {
    if (d.length > 9) return `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6, 9)}-${d.slice(9)}`
    if (d.length > 6) return `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6)}`
    if (d.length > 3) return `${d.slice(0, 3)}.${d.slice(3)}`
    return d
  }
  if (d.length > 12)
    return `${d.slice(0, 2)}.${d.slice(2, 5)}.${d.slice(5, 8)}/${d.slice(8, 12)}-${d.slice(12)}`
  return `${d.slice(0, 2)}.${d.slice(2, 5)}.${d.slice(5, 8)}/${d.slice(8)}`
}

export function plural(n: number, singular: string, pluralForma = `${singular}s`) {
  return `${n.toLocaleString('pt-BR')} ${n === 1 ? singular : pluralForma}`
}

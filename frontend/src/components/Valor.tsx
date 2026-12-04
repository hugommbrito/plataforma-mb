import { formatarMoeda, formatarPercentual, VALOR_OCULTO } from '@/lib/formatos'
import { usePrivacidade } from '@/lib/privacidade'
import { cn } from '@/lib/utils'

type Valor = string | number | null | undefined

interface Props {
  valor: Valor
  tipo?: 'moeda' | 'percentual'
  compacto?: boolean
  className?: string
}

/** Valor em R$ ou % que respeita o modo privacidade. Use sempre que exibir dinheiro ou participação. */
export function Valor({ valor, tipo = 'moeda', compacto, className }: Props) {
  const { oculto } = usePrivacidade()
  const vazio = valor === null || valor === undefined || valor === ''
  let texto: string
  if (oculto && !vazio) texto = tipo === 'moeda' ? `R$ ${VALOR_OCULTO}` : `${VALOR_OCULTO}%`
  else texto = tipo === 'moeda' ? formatarMoeda(valor, { compacto }) : formatarPercentual(valor)
  if (oculto && !vazio) {
    return (
      <span className={cn('tabular whitespace-nowrap', className)}>
        <span aria-hidden>{texto}</span>
        <span className="sr-only">valor oculto</span>
      </span>
    )
  }
  return <span className={cn('tabular whitespace-nowrap', className)}>{texto}</span>
}

/** Formatador para gráficos e textos fora de JSX (eixos, tooltips). */
export function useFormatarValor() {
  const { oculto } = usePrivacidade()
  return {
    oculto,
    moeda: (v: Valor, opcoes?: { compacto?: boolean }) =>
      oculto ? `R$ ${VALOR_OCULTO}` : formatarMoeda(v, opcoes),
    percentual: (v: Valor) => (oculto ? `${VALOR_OCULTO}%` : formatarPercentual(v)),
  }
}

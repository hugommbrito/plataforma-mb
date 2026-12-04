import { useQuery } from '@tanstack/react-query'
import {
  Building2,
  CalendarClock,
  ClipboardList,
  FileWarning,
  Home,
  Landmark,
  Percent,
  Wallet,
} from 'lucide-react'
import type { ReactNode } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { consultas, type Dashboard } from '@/api/consultas'
import { EmptyState } from '@/components/EmptyState'
import { KpiCard } from '@/components/KpiCard'
import { PageHeader } from '@/components/PageHeader'
import { corStatusImovel, Selo } from '@/components/Selo'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useFormatarValor, Valor } from '@/components/Valor'
import { formatarData, formatarPercentual, plural } from '@/lib/formatos'
import { useTitulo } from '@/lib/titulo'

// Tooltip dos gráficos com as cores do tema (o padrão do Recharts é texto escuro, ilegível no escuro).
const ESTILO_TOOLTIP = {
  contentStyle: {
    background: 'var(--popover)',
    border: '1px solid var(--border)',
    borderRadius: 8,
    fontSize: 12,
    color: 'var(--popover-foreground)',
  },
  labelStyle: { color: 'var(--popover-foreground)', fontWeight: 500 },
  itemStyle: { color: 'var(--popover-foreground)' },
}

function prazo(dias: number) {
  if (dias < 0) return <Selo tom="perigo">venceu há {plural(-dias, 'dia')}</Selo>
  if (dias === 0) return <Selo tom="perigo">vence hoje</Selo>
  return <Selo tom={dias <= 15 ? 'alerta' : 'neutro'}>em {plural(dias, 'dia')}</Selo>
}

function Painel({
  titulo,
  descricao,
  icone,
  vazio,
  carregando,
  children,
}: {
  titulo: string
  descricao?: string
  icone: typeof Home
  vazio?: string | false
  carregando?: boolean
  children?: ReactNode
}) {
  return (
    <Card className="gap-3 py-5">
      <CardHeader className="px-5">
        <CardTitle className="text-base">{titulo}</CardTitle>
        {descricao && <CardDescription>{descricao}</CardDescription>}
      </CardHeader>
      <CardContent className="px-5">
        {carregando ? (
          <div className="flex flex-col gap-2">
            <Skeleton className="h-5 w-full" />
            <Skeleton className="h-5 w-4/5" />
            <Skeleton className="h-5 w-3/5" />
          </div>
        ) : vazio ? (
          <EmptyState icone={icone} titulo={vazio} />
        ) : (
          children
        )}
      </CardContent>
    </Card>
  )
}

function GraficoSituacao({
  dados,
  rotulos,
}: {
  dados: Dashboard['por_status']
  rotulos: Record<string, string>
}) {
  const linhas = dados.map((d) => ({ ...d, rotulo: rotulos[d.status] ?? d.status }))
  return (
    <ResponsiveContainer width="100%" height={Math.max(160, linhas.length * 36)}>
      <BarChart data={linhas} layout="vertical" margin={{ left: 8, right: 24 }}>
        <CartesianGrid horizontal={false} stroke="var(--border)" />
        <XAxis
          type="number"
          allowDecimals={false}
          tick={{ fill: 'var(--muted-foreground)', fontSize: 12 }}
          stroke="var(--border)"
        />
        <YAxis
          type="category"
          dataKey="rotulo"
          width={140}
          tick={{ fill: 'var(--foreground)', fontSize: 12 }}
          stroke="var(--border)"
        />
        <Tooltip
          cursor={{ fill: 'var(--muted)', stroke: 'none' }}
          {...ESTILO_TOOLTIP}
          formatter={(v) => [plural(Number(v), 'imóvel', 'imóveis'), '']}
          separator=""
        />
        <Bar dataKey="total" radius={[0, 4, 4, 0]} isAnimationActive={false}>
          {linhas.map((l) => (
            <Cell key={l.status} fill={corStatusImovel(l.status)} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

function GraficoUf({ dados }: { dados: Dashboard['por_uf'] }) {
  const formatar = useFormatarValor()
  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={dados} margin={{ left: -16, right: 8 }}>
        <CartesianGrid vertical={false} stroke="var(--border)" />
        <XAxis dataKey="uf" tick={{ fill: 'var(--foreground)', fontSize: 12 }} stroke="var(--border)" />
        <YAxis
          allowDecimals={false}
          tick={{ fill: 'var(--muted-foreground)', fontSize: 12 }}
          stroke="var(--border)"
        />
        <Tooltip
          cursor={{ fill: 'var(--muted)', stroke: 'none' }}
          {...ESTILO_TOOLTIP}
          formatter={(v, _nome, item) => [
            `${plural(Number(v), 'imóvel', 'imóveis')} · ${formatar.moeda(item.payload.valor_mercado, { compacto: true })}`,
            '',
          ]}
          separator=""
        />
        <Bar dataKey="total" fill="var(--chart-1)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export function PaginaDashboard() {
  useTitulo('Dashboard')
  const { data, isPending, isError, refetch } = useQuery(consultas.dashboard())
  const { data: meta } = useQuery(consultas.meta())
  const rotulosStatus = Object.fromEntries((meta?.enums.imovel_status ?? []).map((o) => [o.valor, o.label]))
  const k = data?.kpis

  if (isError) {
    return (
      <EmptyState
        icone={FileWarning}
        titulo="Não foi possível carregar o dashboard"
        acao={
          <Button variant="outline" onClick={() => refetch()}>
            Tentar de novo
          </Button>
        }
      />
    )
  }

  return (
    <>
      <PageHeader
        titulo="Dashboard"
        descricao={data ? `Situação em ${formatarData(data.hoje)}` : undefined}
      />

      <section aria-label="Indicadores" className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <KpiCard
          titulo="Imóveis"
          icone={Building2}
          carregando={isPending}
          valor={k?.total_imoveis.toLocaleString('pt-BR')}
          detalhe="no patrimônio (sem vendidos)"
        />
        <KpiCard
          titulo="Ocupação"
          icone={Percent}
          carregando={isPending}
          valor={k && formatarPercentual(k.ocupacao, 0)}
          detalhe={k && `${k.imoveis_alugados} alugados de ${k.imoveis_locaveis} locáveis`}
        />
        <KpiCard
          titulo="Aluguel mensal contratado"
          icone={Wallet}
          carregando={isPending}
          valor={k && <Valor valor={k.aluguel_mensal_contratado} />}
          detalhe={k && plural(k.contratos_vigentes, 'contrato vigente', 'contratos vigentes')}
        />
        <KpiCard
          titulo="Valor de mercado"
          icone={Landmark}
          carregando={isPending}
          valor={k && <Valor valor={k.valor_mercado_total} />}
          detalhe="soma dos imóveis com valor informado"
        />
        <KpiCard
          titulo="Valor interno (holding)"
          icone={Home}
          carregando={isPending}
          valor={k && <Valor valor={k.valor_interno_total} />}
          detalhe="parte dos proprietários da família"
        />
        <KpiCard
          titulo="Cadastros incompletos"
          icone={ClipboardList}
          carregando={isPending}
          valor={data?.cadastro_incompleto.length.toLocaleString('pt-BR')}
          detalhe="imóveis com dados faltando"
        />
      </section>

      <section aria-label="Gráficos" className="mb-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Painel
          titulo="Imóveis por situação"
          icone={Building2}
          carregando={isPending}
          vazio={data?.por_status.length === 0 && 'Nenhum imóvel cadastrado'}
        >
          {data && <GraficoSituacao dados={data.por_status} rotulos={rotulosStatus} />}
        </Painel>
        <Painel
          titulo="Imóveis por estado"
          descricao="Sem vendidos"
          icone={Building2}
          carregando={isPending}
          vazio={data?.por_uf.length === 0 && 'Nenhum imóvel com UF'}
        >
          {data && <GraficoUf dados={data.por_uf} />}
        </Painel>
      </section>

      <section aria-label="Atenção" className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Painel
          titulo="Contratos vencendo"
          descricao="Vigentes que terminam nos próximos 60 dias"
          icone={CalendarClock}
          carregando={isPending}
          vazio={data?.contratos_vencendo.length === 0 && 'Nenhum contrato vence nos próximos 60 dias'}
        >
          <ul className="divide-y">
            {data?.contratos_vencendo.map((c) => (
              <li key={c.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                <div className="min-w-0">
                  <p className="truncate font-medium">{c.imovel}</p>
                  <p className="truncate text-xs text-muted-foreground">
                    {c.cliente} · termina em {formatarData(c.data_fim)}
                  </p>
                </div>
                {prazo(c.dias)}
              </li>
            ))}
          </ul>
        </Painel>
        <Painel
          titulo="Documentos com vencimento"
          descricao="Vencidos há até 30 dias e a vencer nos próximos 30"
          icone={FileWarning}
          carregando={isPending}
          vazio={data?.documentos_vencendo.length === 0 && 'Nenhum documento vence nesse período'}
        >
          <ul className="divide-y">
            {data?.documentos_vencendo.map((d) => (
              <li key={d.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                <div className="min-w-0">
                  <p className="truncate font-medium">{d.descricao || d.tipo}</p>
                  <p className="truncate text-xs text-muted-foreground">
                    {d.tipo} · {d.vinculado_a} · {formatarData(d.vencimento)}
                  </p>
                </div>
                {prazo(d.dias)}
              </li>
            ))}
          </ul>
        </Painel>
        <Painel
          titulo="Cadastro incompleto"
          descricao="Imóveis do patrimônio sem área, endereço, titular do registro ou valor de mercado"
          icone={ClipboardList}
          carregando={isPending}
          vazio={data?.cadastro_incompleto.length === 0 && 'Todos os imóveis estão com o cadastro completo'}
        >
          <ul className="max-h-80 divide-y overflow-y-auto">
            {data?.cadastro_incompleto.map((i) => (
              <li key={i.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
                <span className="font-medium">{i.nome}</span>
                <span className="flex flex-wrap gap-1">
                  {i.faltando.map((f) => (
                    <Selo key={f} tom="alerta">
                      {f}
                    </Selo>
                  ))}
                </span>
              </li>
            ))}
          </ul>
        </Painel>
      </section>
    </>
  )
}

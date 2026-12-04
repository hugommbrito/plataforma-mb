import { useMutation } from '@tanstack/react-query'
import { useRouteContext } from '@tanstack/react-router'
import { type FormEvent, useState } from 'react'
import { toast } from 'sonner'
import { api, dados, ErroApi } from '@/api/client'
import { PageHeader } from '@/components/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useTitulo } from '@/lib/titulo'

function Campo({
  id,
  rotulo,
  valor,
  aoMudar,
  erros,
  autoComplete,
  ajuda,
}: {
  id: string
  rotulo: string
  valor: string
  aoMudar: (v: string) => void
  erros?: string[]
  autoComplete: string
  ajuda?: string
}) {
  const idErro = `${id}-erro`
  const idAjuda = `${id}-ajuda`
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id}>{rotulo}</Label>
      <Input
        id={id}
        type="password"
        autoComplete={autoComplete}
        value={valor}
        onChange={(e) => aoMudar(e.target.value)}
        aria-invalid={erros?.length ? true : undefined}
        aria-describedby={
          [erros?.length ? idErro : null, ajuda ? idAjuda : null].filter(Boolean).join(' ') || undefined
        }
        className="text-base sm:text-sm"
      />
      {ajuda && !erros?.length && (
        <p id={idAjuda} className="text-xs text-muted-foreground">
          {ajuda}
        </p>
      )}
      {erros?.map((erro) => (
        <p key={erro} id={idErro} className="text-xs text-perigo">
          {erro}
        </p>
      ))}
    </div>
  )
}

export function PaginaConta() {
  useTitulo('Minha conta')
  const { me } = useRouteContext({ from: '/autenticado' })
  const [atual, setAtual] = useState('')
  const [nova, setNova] = useState('')
  const [confirmacao, setConfirmacao] = useState('')
  const [erros, setErros] = useState<Record<string, string[]>>({})

  const trocar = useMutation({
    mutationFn: () =>
      dados(api.POST('/api/v1/auth/senha/', { body: { senha_atual: atual, nova_senha: nova } })),
    meta: { silencioso: true },
    onSuccess: () => {
      toast.success('Senha alterada. Outras sessões abertas foram encerradas.')
      setAtual('')
      setNova('')
      setConfirmacao('')
      setErros({})
    },
    onError: (erro) => {
      if (erro instanceof ErroApi && Object.keys(erro.campos).length) setErros(erro.campos)
      else toast.error(erro.message)
    },
  })

  function enviar(e: FormEvent) {
    e.preventDefault()
    if (nova !== confirmacao) {
      setErros({ confirmacao: ['As senhas não conferem.'] })
      return
    }
    setErros({})
    trocar.mutate()
  }

  return (
    <>
      <PageHeader titulo="Minha conta" descricao={`${me.nome} · ${me.papel}`} />
      <Card className="max-w-md">
        <CardHeader>
          <CardTitle className="text-base">Trocar senha</CardTitle>
          <CardDescription>Ao trocar, as sessões abertas em outros aparelhos são encerradas.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={enviar} className="flex flex-col gap-4" noValidate>
            <Campo
              id="senha-atual"
              rotulo="Senha atual"
              valor={atual}
              aoMudar={setAtual}
              erros={erros.senha_atual}
              autoComplete="current-password"
            />
            <Campo
              id="nova-senha"
              rotulo="Nova senha"
              valor={nova}
              aoMudar={setNova}
              erros={erros.nova_senha}
              autoComplete="new-password"
              ajuda="Mínimo de 8 caracteres; não pode ser só números nem parecida com seu usuário."
            />
            <Campo
              id="confirmacao"
              rotulo="Confirme a nova senha"
              valor={confirmacao}
              aoMudar={setConfirmacao}
              erros={erros.confirmacao}
              autoComplete="new-password"
            />
            <Button
              type="submit"
              disabled={trocar.isPending || !atual || !nova || !confirmacao}
              className="self-start"
            >
              {trocar.isPending ? 'Salvando…' : 'Trocar senha'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </>
  )
}

import { useQueryClient } from '@tanstack/react-query'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { House, Loader2 } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { api, dados, ErroApi, garantirCsrf } from '@/api/client'
import { consultas } from '@/api/consultas'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

export function PaginaLogin() {
  const { voltar } = useSearch({ from: '/login' })
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [username, setUsername] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    document.title = 'Entrar · Plataforma MB'
    garantirCsrf()
  }, [])

  async function entrar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    try {
      await garantirCsrf()
      const me = await dados(api.POST('/api/v1/auth/login/', { body: { username, password: senha } }))
      queryClient.setQueryData(consultas.me().queryKey, me)
      navigate({ to: voltar ?? '/', replace: true })
    } catch (falha) {
      if (falha instanceof ErroApi && falha.status === 429) {
        setErro('Muitas tentativas. Aguarde um minuto e tente de novo.')
      } else {
        setErro(falha instanceof ErroApi ? falha.message : 'Não foi possível conectar. Tente de novo.')
      }
    } finally {
      setEnviando(false)
    }
  }

  return (
    <main className="flex min-h-dvh items-center justify-center bg-muted/40 px-4 py-10">
      <Card className="w-full max-w-sm">
        <CardHeader className="items-center text-center">
          <span className="mx-auto mb-2 flex size-10 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <House className="size-5" aria-hidden />
          </span>
          <CardTitle className="text-lg">Plataforma MB</CardTitle>
          <CardDescription>Entre com seu usuário e senha.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={entrar} className="flex flex-col gap-4" noValidate>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="username">Usuário</Label>
              <Input
                id="username"
                autoComplete="username"
                autoCapitalize="none"
                autoCorrect="off"
                spellCheck={false}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="text-base sm:text-sm"
                required
                autoFocus
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="senha">Senha</Label>
              <Input
                id="senha"
                type="password"
                autoComplete="current-password"
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                className="text-base sm:text-sm"
                required
              />
            </div>
            {erro && (
              <p role="alert" className="rounded-md bg-perigo-fundo px-3 py-2 text-sm text-perigo">
                {erro}
              </p>
            )}
            <Button type="submit" disabled={enviando || !username || !senha} className="w-full">
              {enviando && <Loader2 className="animate-spin" aria-hidden />}
              {enviando ? 'Entrando…' : 'Entrar'}
            </Button>
            <p className="text-center text-xs text-muted-foreground">
              Esqueceu a senha? Peça ao administrador para redefini-la.
            </p>
          </form>
        </CardContent>
      </Card>
    </main>
  )
}

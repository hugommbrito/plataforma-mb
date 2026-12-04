import { type ReactNode, useState } from 'react'
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'

/**
 * Confirmação antes de ações destrutivas ou irreversíveis. `aoConfirmar` pode ser assíncrona:
 * o diálogo fica aberto (botão em espera) até ela terminar, e continua aberto se ela lançar erro.
 */
export function ConfirmDialog({
  gatilho,
  titulo,
  descricao,
  rotuloConfirmar = 'Confirmar',
  destrutivo = false,
  aoConfirmar,
}: {
  gatilho: ReactNode
  titulo: string
  descricao: ReactNode
  rotuloConfirmar?: string
  destrutivo?: boolean
  aoConfirmar: () => unknown | Promise<unknown>
}) {
  const [aberto, setAberto] = useState(false)
  const [executando, setExecutando] = useState(false)

  async function confirmar() {
    setExecutando(true)
    try {
      await aoConfirmar()
      setAberto(false)
    } finally {
      setExecutando(false)
    }
  }

  return (
    <AlertDialog open={aberto} onOpenChange={setAberto}>
      <AlertDialogTrigger asChild>{gatilho}</AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{titulo}</AlertDialogTitle>
          <AlertDialogDescription>{descricao}</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={executando}>Cancelar</AlertDialogCancel>
          <Button variant={destrutivo ? 'destructive' : 'default'} onClick={confirmar} disabled={executando}>
            {executando ? 'Aguarde…' : rotuloConfirmar}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}

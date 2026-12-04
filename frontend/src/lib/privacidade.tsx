import { createContext, type ReactNode, useContext, useMemo, useState } from 'react'
import { gravar, ler } from './armazenamento'

// Modo privacidade: esconde valores em R$ e percentuais (ex.: ao compartilhar a tela).
// Fica salvo neste navegador.
const CHAVE = 'mb.privacidade'

interface PrivacidadeContexto {
  oculto: boolean
  alternar: () => void
}

const Contexto = createContext<PrivacidadeContexto | null>(null)

export function PrivacidadeProvider({ children }: { children: ReactNode }) {
  const [oculto, setOculto] = useState(() => ler(CHAVE) === '1')
  const valor = useMemo(
    () => ({
      oculto,
      alternar: () =>
        setOculto((atual) => {
          gravar(CHAVE, atual ? '0' : '1')
          return !atual
        }),
    }),
    [oculto],
  )
  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>
}

export function usePrivacidade() {
  const contexto = useContext(Contexto)
  if (!contexto) throw new Error('usePrivacidade fora do PrivacidadeProvider')
  return contexto
}

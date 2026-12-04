import { createContext, type ReactNode, useContext, useEffect, useMemo, useState } from 'react'
import { gravar, ler } from './armazenamento'

export type PreferenciaTema = 'sistema' | 'claro' | 'escuro'

const CHAVE = 'mb.tema' // também lida pelo script inline de index.html

interface TemaContexto {
  preferencia: PreferenciaTema
  escuro: boolean
  definir: (preferencia: PreferenciaTema) => void
}

const Contexto = createContext<TemaContexto | null>(null)

function sistemaEscuro() {
  return window.matchMedia('(prefers-color-scheme: dark)').matches
}

export function TemaProvider({ children }: { children: ReactNode }) {
  const [preferencia, setPreferencia] = useState<PreferenciaTema>(
    () => (ler(CHAVE) as PreferenciaTema | null) ?? 'sistema',
  )
  const [escuroDoSistema, setEscuroDoSistema] = useState(sistemaEscuro)

  useEffect(() => {
    const consulta = window.matchMedia('(prefers-color-scheme: dark)')
    const aoMudar = () => setEscuroDoSistema(consulta.matches)
    consulta.addEventListener('change', aoMudar)
    return () => consulta.removeEventListener('change', aoMudar)
  }, [])

  const escuro = preferencia === 'escuro' || (preferencia === 'sistema' && escuroDoSistema)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', escuro)
  }, [escuro])

  const valor = useMemo(
    () => ({
      preferencia,
      escuro,
      definir: (nova: PreferenciaTema) => {
        gravar(CHAVE, nova)
        setPreferencia(nova)
      },
    }),
    [preferencia, escuro],
  )

  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>
}

export function useTema() {
  const contexto = useContext(Contexto)
  if (!contexto) throw new Error('useTema fora do TemaProvider')
  return contexto
}

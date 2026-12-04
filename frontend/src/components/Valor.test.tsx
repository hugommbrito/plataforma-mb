import { act, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { PrivacidadeProvider, usePrivacidade } from '@/lib/privacidade'
import { Valor } from './Valor'

let alternar: () => void = () => {}
function Captura() {
  alternar = usePrivacidade().alternar
  return null
}

afterEach(() => localStorage.clear())

describe('Valor e modo privacidade', () => {
  it('mostra o valor e o esconde ao ativar o modo privacidade', () => {
    const { container } = render(
      <PrivacidadeProvider>
        <Captura />
        <Valor valor="1500" />
        <Valor valor="0.5" tipo="percentual" />
        <Valor valor={null} />
      </PrivacidadeProvider>,
    )
    expect(container.textContent).toBe('R$ 1.500,0050,00%—')

    act(() => alternar())
    expect(container.textContent).toContain('R$ ••••')
    expect(container.textContent).toContain('••••%')
    expect(container.textContent).not.toContain('1.500')
    expect(container.textContent?.endsWith('—')).toBe(true) // vazio continua vazio
    expect(screen.getAllByText('valor oculto')).toHaveLength(2)
    expect(localStorage.getItem('mb.privacidade')).toBe('1')
  })

  it('lembra a preferência', () => {
    localStorage.setItem('mb.privacidade', '1')
    const { container } = render(
      <PrivacidadeProvider>
        <Valor valor="1500" />
      </PrivacidadeProvider>,
    )
    expect(container.textContent).not.toContain('1.500')
  })
})

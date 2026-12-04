import { expect, it } from 'vitest'
import { normalizar } from './texto'

it('remove acentos e caixa', () => {
  expect(normalizar('João Pessoa — AÇÃO')).toBe('joao pessoa — acao')
})

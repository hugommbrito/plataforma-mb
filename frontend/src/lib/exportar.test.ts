import { describe, expect, it } from 'vitest'
import { celula } from './exportar'

describe('celula da exportação', () => {
  it('números viram número com formato (somáveis no Excel)', () => {
    expect(celula('1234.50', 'moeda')).toEqual({ value: 1234.5, type: Number, format: '#,##0.00' })
    expect(celula('0.25', 'percentual')).toEqual({ value: 0.25, type: Number, format: '0.00%' })
  })
  it('datas viram Date local, sem deslocar o dia', () => {
    const c = celula('2026-03-01', 'data') as { value: Date }
    expect([c.value.getFullYear(), c.value.getMonth(), c.value.getDate()]).toEqual([2026, 2, 1])
  })
  it('vazio vira célula vazia e texto vira string', () => {
    expect(celula(null, 'moeda')).toBeNull()
    expect(celula('', 'texto')).toBeNull()
    expect(celula(12, 'texto')).toBe('12')
  })
})

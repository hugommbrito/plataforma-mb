import { describe, expect, it } from 'vitest'
import {
  formatarCpfCnpj,
  formatarData,
  formatarMoeda,
  formatarNumero,
  formatarPercentual,
  plural,
} from './formatos'

describe('formatarMoeda', () => {
  it('formata decimais vindos da API como string', () => {
    expect(formatarMoeda('1234.5')).toBe('R$ 1.234,50')
    expect(formatarMoeda(0)).toBe('R$ 0,00')
    expect(formatarMoeda('-10')).toBe('-R$ 10,00')
  })
  it('vazio vira travessão', () => {
    expect(formatarMoeda(null)).toBe('—')
    expect(formatarMoeda('')).toBe('—')
    expect(formatarMoeda('abc')).toBe('—')
  })
  it('compacto', () => {
    expect(formatarMoeda('2500000', { compacto: true })).toBe('R$ 2,5 mi')
  })
})

describe('formatarPercentual', () => {
  it('recebe fração (0–1)', () => {
    expect(formatarPercentual('0.75')).toBe('75,00%')
    expect(formatarPercentual(0.3333, 0)).toBe('33%')
    expect(formatarPercentual(undefined)).toBe('—')
  })
})

describe('formatarData', () => {
  it('não converte fuso: a data da API é a data exibida', () => {
    expect(formatarData('2026-03-01')).toBe('01/03/2026')
    expect(formatarData(null)).toBe('—')
  })
})

describe('formatarCpfCnpj (máscara progressiva)', () => {
  it.each([
    ['123', '123'],
    ['1234', '123.4'],
    ['1234567', '123.456.7'],
    ['12345678901', '123.456.789-01'],
    ['123.456.789-01', '123.456.789-01'],
    ['123456789012', '12.345.678/9012'],
    ['12345678000199', '12.345.678/0001-99'],
    ['123456780001991234', '12.345.678/0001-99'],
  ])('%s → %s', (entrada, saida) => {
    expect(formatarCpfCnpj(entrada)).toBe(saida)
  })
})

describe('outros', () => {
  it('formatarNumero e plural', () => {
    expect(formatarNumero('1234.567', 2)).toBe('1.234,57')
    expect(plural(1, 'imóvel', 'imóveis')).toBe('1 imóvel')
    expect(plural(1200, 'imóvel', 'imóveis')).toBe('1.200 imóveis')
  })
})

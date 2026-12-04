// localStorage pode lançar (modo privado, armazenamento bloqueado): preferências são só conveniência.
export function ler(chave: string): string | null {
  try {
    return localStorage.getItem(chave)
  } catch {
    return null
  }
}

export function gravar(chave: string, valor: string) {
  try {
    localStorage.setItem(chave, valor)
  } catch {
    // sem armazenamento, a preferência vale só nesta aba
  }
}

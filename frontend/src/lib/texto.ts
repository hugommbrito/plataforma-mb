/** Sem acento e sem caixa: "João" e "joao" casam. Mesma regra da busca do backend (core/api/busca.py). */
export function normalizar(texto: string): string {
  return texto
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLocaleLowerCase('pt-BR')
}

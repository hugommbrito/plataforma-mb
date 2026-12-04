import { Outlet } from '@tanstack/react-router'
import { useState } from 'react'
import type { Usuario } from '@/api/consultas'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { BarraSuperior } from './BarraSuperior'
import { BuscaGlobal } from './BuscaGlobal'
import { Marca, Sidebar } from './Sidebar'

export function AppShell({ me }: { me: Usuario }) {
  const [menuAberto, setMenuAberto] = useState(false)
  const [buscaAberta, setBuscaAberta] = useState(false)

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15rem_1fr]">
      <a
        href="#conteudo"
        className="sr-only z-50 rounded-md bg-primary px-3 py-2 text-primary-foreground focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        Pular para o conteúdo
      </a>

      <aside className="no-print sticky top-0 hidden h-dvh flex-col overflow-y-auto border-r bg-sidebar lg:flex">
        <div className="flex h-14 items-center border-b px-3">
          <Marca />
        </div>
        <Sidebar me={me} />
      </aside>

      <Sheet open={menuAberto} onOpenChange={setMenuAberto}>
        <SheetContent side="left" className="w-72 bg-sidebar p-0">
          <SheetHeader className="h-14 justify-center border-b px-3">
            <SheetTitle asChild>
              <div>
                <Marca />
              </div>
            </SheetTitle>
            <SheetDescription className="sr-only">Navegação principal</SheetDescription>
          </SheetHeader>
          <Sidebar me={me} aoNavegar={() => setMenuAberto(false)} />
        </SheetContent>
      </Sheet>

      <div className="flex min-w-0 flex-col">
        <BarraSuperior
          me={me}
          aoAbrirMenu={() => setMenuAberto(true)}
          aoAbrirBusca={() => setBuscaAberta(true)}
        />
        <main id="conteudo" className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>

      <BuscaGlobal me={me} aberto={buscaAberta} setAberto={setBuscaAberta} />
    </div>
  )
}

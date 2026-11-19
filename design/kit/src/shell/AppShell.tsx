import { Outlet } from 'react-router'

import { Backdrop } from './Backdrop'
import { SampleProvider } from './sample'
import { Sidebar } from './Sidebar'

/** The window: dotted paper, the glows, the sidebar, and the current screen. */
export function AppShell() {
  return (
    <SampleProvider>
      <div className="canvas-dots relative flex min-h-dvh min-w-[1240px] gap-3 overflow-x-clip p-3">
        <Backdrop />
        <Sidebar />
        <main className="relative flex min-w-0 flex-1 flex-col">
          <Outlet />
        </main>
      </div>
    </SampleProvider>
  )
}

import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useState } from 'react'

import { Button } from '@/components/Button'
import { DATA_SOURCE } from '@/data'
import { t } from '@/i18n'

// While the screens run on sample data, anything that would really act (send,
// approve, save a key) says so instead of pretending to work.

type SampleContextValue = {
  /** Call from a control that is not wired up yet. `action` completes "this would …". */
  notConnected: (action: string) => void
}

const SampleContext = createContext<SampleContextValue>({ notConnected: () => {} })

const NOTICE_MS = 7000

export function useSample(): SampleContextValue {
  return useContext(SampleContext)
}

export function SampleProvider({ children }: { children: ReactNode }) {
  const [message, setMessage] = useState<string | null>(DATA_SOURCE === 'sample' ? t.shell.sample.notice : null)
  const notConnected = useCallback((action: string) => setMessage(t.shell.sample.notConnected(action)), [])
  const value = useMemo(() => ({ notConnected }), [notConnected])

  // The notice sits over the bottom of the screen, so it steps aside by itself.
  useEffect(() => {
    if (!message) {
      return
    }

    const timer = window.setTimeout(() => setMessage(null), NOTICE_MS)

    return () => window.clearTimeout(timer)
  }, [message])

  useEffect(() => {
    if (DATA_SOURCE === 'sample') {
      document.title = t.shell.sample.windowTitle
    }
  }, [])

  return (
    <SampleContext.Provider value={value}>
      {children}
      {message && (
        <div
          role="status"
          className="fixed right-5 bottom-5 z-50 flex max-w-[440px] items-center gap-3 rounded-row bg-ink py-2.5 pr-2.5 pl-4 text-small text-on-ink shadow-float"
        >
          <span className="flex-1">{message}</span>
          <Button variant="primary" className="border-on-ink bg-white text-ink hover:bg-white/85" onClick={() => setMessage(null)}>
            {t.shell.sample.dismiss}
          </Button>
        </div>
      )}
    </SampleContext.Provider>
  )
}

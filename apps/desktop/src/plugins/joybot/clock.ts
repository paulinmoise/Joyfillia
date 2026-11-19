import { useEffect, useState } from 'react'

/** The current time in milliseconds, refreshed on its own so that "working",
 *  "2h ago" and today's date stay true on a screen that is left open. */
export function useNow(intervalMs = 15_000): number {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), intervalMs)

    return () => clearInterval(timer)
  }, [intervalMs])

  return now
}

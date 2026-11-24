import { type FormEvent, useEffect, useState } from 'react'

import { account as words } from '../i18n/en/account'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { accountApi, type CodeSent, saidWhy } from './api'

const text = words.signIn

/** How long before "Send it again" may be pressed, in seconds. */
export const AGAIN_AFTER_S = 60

const FIELD =
  'glass-field h-[52px] min-w-0 rounded-group px-4 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink'

/** The digits of a code as typed: anything else is left out, at most 8. */
export function codeDigits(typed: string): string {
  return typed.replace(/[^0-9]/g, '').slice(0, 8)
}

/** Seconds left until "Send it again" may be pressed, counting down once a second. */
function useCountdown(from: number, restart: unknown): number {
  const [left, setLeft] = useState(from)

  useEffect(() => {
    setLeft(from)

    const timer = setInterval(() => setLeft(now => Math.max(0, now - 1)), 1000)

    return () => clearInterval(timer)
  }, [from, restart])

  return left
}

/**
 * Sign in with a code sent by email: step 1 asks for the email, step 2 for the 8-digit code. A dialog over
 * the page, as New Workspace (JF-05). The add-on keeps the account's token; this screen never sees it.
 */
export function SignIn({
  off = null,
  onClose,
  onSignedIn
}: {
  /** Why the online service is off, said in the dialog; then nothing can be sent. Null when it is on. */
  off?: null | string
  onClose: () => void
  onSignedIn: (email: string) => void
}) {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState<CodeSent | null>(null)
  const [code, setCode] = useState('')
  const [error, setError] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)
  const left = useCountdown(AGAIN_AFTER_S, sent)

  const send = (to: string) => {
    setBusy(true)
    setError(null)
    accountApi
      .askCode(to)
      .then(next => {
        setSent(next)
        setCode('')
      })
      .catch((failure: unknown) => setError(saidWhy(failure, words.failed)))
      .finally(() => setBusy(false))
  }

  const askCode = (event: FormEvent) => {
    event.preventDefault()

    if (!busy && !off && email.trim()) {
      send(email.trim())
    }
  }

  const signIn = (event: FormEvent) => {
    event.preventDefault()

    if (busy || !sent || code.length !== 8) {
      return
    }

    setBusy(true)
    setError(null)
    accountApi
      .signIn(sent.requestId, code)
      .then(done => {
        onSignedIn(done.email)
        onClose()
      })
      .catch((failure: unknown) => setError(saidWhy(failure, words.failed)))
      .finally(() => setBusy(false))
  }

  const problem = error && (
    <p className="text-small font-semibold text-stop-ink" role="alert">
      {error}
    </p>
  )

  const foot = <p className="text-small text-ink-soft">{text.noNeed}</p>

  if (!sent) {
    return (
      <Dialog className="w-[560px]" onClose={onClose} title={text.title}>
        <form className="flex flex-col gap-5" onSubmit={askCode}>
          <input
            aria-label={text.email}
            autoComplete="email"
            autoFocus
            className={FIELD}
            maxLength={254}
            onChange={event => setEmail(event.target.value)}
            placeholder={text.email}
            type="email"
            value={email}
          />
          {off && (
            <p className="text-small font-semibold" role="status">
              {off}
            </p>
          )}
          {problem}
          <div className="flex items-center justify-end gap-2">
            <span className="mr-auto">{foot}</span>
            <Button onClick={onClose} size="md" variant="outline">
              {text.cancel}
            </Button>
            <Button disabled={busy || Boolean(off) || !email.trim()} size="md" type="submit">
              {text.send}
            </Button>
          </div>
        </form>
      </Dialog>
    )
  }

  return (
    <Dialog className="w-[560px]" onClose={onClose} title={text.title}>
      <form className="flex flex-col gap-5" onSubmit={signIn}>
        <p className="-mt-2 text-body-lg text-ink-soft">{text.sent(sent.email)}</p>
        <input
          aria-label={text.code}
          autoComplete="one-time-code"
          autoFocus
          className={`${FIELD} font-mono tracking-[0.3em]`}
          inputMode="numeric"
          onChange={event => setCode(codeDigits(event.target.value))}
          placeholder="00000000"
          value={code}
        />
        {problem}
        <div className="flex items-center justify-end gap-2">
          <Button className="mr-auto" disabled={busy || left > 0} onClick={() => send(sent.email)} variant="outline">
            {left > 0 ? text.againIn(left) : text.again}
          </Button>
          <Button disabled={busy || code.length !== 8} size="md" type="submit">
            {text.submit}
          </Button>
        </div>
        {foot}
      </form>
    </Dialog>
  )
}

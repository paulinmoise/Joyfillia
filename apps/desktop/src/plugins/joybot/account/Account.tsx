import { type FormEvent, useCallback, useEffect, useId, useState } from 'react'

import { account as words } from '../i18n/en/account'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { Glass } from '../ui/components/Glass'

import { accountApi, type AccountStatus, type CodeSent, saidWhy } from './api'
import { codeDigits, SignIn } from './SignIn'
import { SyncCard } from './SyncCard'

const text = words.card

/**
 * Your account (D1, JF-26): a page in the work area. This phase draws the Account card, the foot
 * "Delete my account" and, against the test service, the line that says so. Pro (3c), Credits (12),
 * Your links (10) and the plugins on other computers (14b) add their cards between them.
 * Nothing shown is sample data: an account the Owner has not signed in to shows its honest empty state.
 */
export function Account() {
  const [status, setStatus] = useState<AccountStatus | null>(null)
  const [unreachable, setUnreachable] = useState(false)
  const [signingIn, setSigningIn] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [said, setSaid] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)

  const read = useCallback(
    () =>
      accountApi
        .status()
        .then(next => {
          setStatus(next)
          setUnreachable(false)
        })
        .catch(() => setUnreachable(true)),
    []
  )

  useEffect(() => {
    void read()
  }, [read])

  const signOut = (everywhere: boolean) => {
    if (busy) {
      return
    }

    setBusy(true)
    setSaid(null)
    accountApi
      .signOut(everywhere)
      .then(done => setSaid(everywhere ? text.everywhere : done.toldService ? null : text.notTold))
      .catch((failure: unknown) => setSaid(saidWhy(failure, words.failed)))
      .then(read)
      .finally(() => setBusy(false))
  }

  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      <div className="flex w-full max-w-[1140px] flex-col gap-3.5">
        {status?.testService && (
          <p className="self-start rounded-full border-[1.5px] border-ink px-3.5 py-1 text-small font-bold" role="note">
            {words.testService}
          </p>
        )}
        {status === null ? (
          <p className="px-2 text-body text-ink-soft" role="status">
            {unreachable ? words.unreachable : words.loading}
          </p>
        ) : (
          <>
            <AccountCard
              busy={busy}
              onSignIn={() => setSigningIn(true)}
              onSignOut={signOut}
              said={said}
              status={status}
            />
            <SyncCard signedIn={status.signedIn} />
            {status.signedIn && (
              <button
                className="self-start px-[26px] text-body font-semibold text-stop-ink underline decoration-1 underline-offset-2"
                disabled={busy}
                onClick={() => setDeleting(true)}
                type="button"
              >
                {words.delete.open}
              </button>
            )}
          </>
        )}
      </div>
      {signingIn && (
        <SignIn
          off={status && !status.on ? (status.sentence ?? words.signIn.off) : null}
          onClose={() => setSigningIn(false)}
          onSignedIn={() => {
            setSaid(null)
            void read()
          }}
        />
      )}
      {deleting && (
        <DeleteAccount
          onClose={() => setDeleting(false)}
          onDeleted={() => {
            setSaid(words.delete.done)
            void read()
          }}
        />
      )}
    </div>
  )
}

/** Card 1: who is signed in, or why an account is not needed. */
function AccountCard({
  busy,
  onSignIn,
  onSignOut,
  said,
  status
}: {
  busy: boolean
  onSignIn: () => void
  onSignOut: (everywhere: boolean) => void
  said: null | string
  status: AccountStatus
}) {
  const id = useId()

  return (
    <Glass aria-labelledby={id} className="flex shrink-0 flex-col gap-3 px-[28px] pt-5 pb-[22px]" level="panel" role="region">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <h2 className="font-display text-title-lg font-semibold tracking-title" id={id}>
            {text.title}
          </h2>
          {status.signedIn ? (
            <p className="truncate text-body-lg text-ink-soft">
              {status.email ? (
                <>
                  {text.signedInAs} <strong className="font-semibold text-ink">{status.email}</strong>
                </>
              ) : (
                text.signedIn
              )}
            </p>
          ) : (
            <p className="text-body-lg text-ink-soft">{text.none}</p>
          )}
        </div>
        {status.signedIn ? (
          <div className="flex items-center gap-4">
            <Button disabled={busy} onClick={() => onSignOut(false)} size="md" variant="outline">
              {text.signOut}
            </Button>
            <button
              className="text-body font-semibold underline decoration-1 underline-offset-2 disabled:opacity-40"
              disabled={busy || !status.on}
              onClick={() => onSignOut(true)}
              type="button"
            >
              {text.signOutEverywhere}
            </button>
          </div>
        ) : (
          // Pressable when the service is off too: the dialog then says why and sends nothing (brief 140).
          <Button disabled={busy} onClick={onSignIn} size="md">
            {text.signIn}
          </Button>
        )}
      </div>
      {(said ?? status.sentence) && (
        <p className="text-small font-semibold" role="status">
          {said ?? status.sentence}
        </p>
      )}
    </Glass>
  )
}

/** "Delete my account": says what is deleted, sends a fresh code to the account's email, deletes with it. */
function DeleteAccount({ onClose, onDeleted }: { onClose: () => void; onDeleted: () => void }) {
  const del = words.delete
  const [sent, setSent] = useState<CodeSent | null>(null)
  const [code, setCode] = useState('')
  const [error, setError] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)

  const ask = () => {
    setBusy(true)
    setError(null)
    accountApi
      .askDeleteCode()
      .then(setSent)
      .catch((failure: unknown) => setError(saidWhy(failure, words.failed)))
      .finally(() => setBusy(false))
  }

  const confirm = (event: FormEvent) => {
    event.preventDefault()

    if (busy || !sent || code.length !== 8) {
      return
    }

    setBusy(true)
    setError(null)
    accountApi
      .deleteAccount(sent.requestId, code)
      .then(() => {
        onDeleted()
        onClose()
      })
      .catch((failure: unknown) => setError(saidWhy(failure, words.failed)))
      .finally(() => setBusy(false))
  }

  return (
    <Dialog className="w-[560px]" onClose={onClose} title={del.title}>
      <form className="flex flex-col gap-5" onSubmit={confirm}>
        <p className="-mt-2 text-body-lg text-ink-soft">{del.what}</p>
        {sent && (
          <>
            <p className="text-body-lg">{del.sent(sent.email)}</p>
            <input
              aria-label={del.code}
              autoComplete="one-time-code"
              autoFocus
              className="glass-field h-[52px] rounded-group px-4 font-mono text-body-lg font-semibold tracking-[0.3em] outline-none focus-visible:border-ink"
              inputMode="numeric"
              onChange={event => setCode(codeDigits(event.target.value))}
              placeholder="00000000"
              value={code}
            />
          </>
        )}
        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}
        <div className="flex items-center justify-end gap-2">
          <Button onClick={onClose} size="md" variant="outline">
            {del.keep}
          </Button>
          {sent ? (
            <Button disabled={busy || code.length !== 8} size="md" type="submit">
              {del.confirm}
            </Button>
          ) : (
            <Button disabled={busy} onClick={ask} size="md">
              {del.send}
            </Button>
          )}
        </div>
      </form>
    </Dialog>
  )
}

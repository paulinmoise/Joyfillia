import { type FormEvent, type ReactNode, useCallback, useEffect, useRef, useState } from 'react'

import { CHIEF_OF_STAFF_ID } from '../agents'
import { refusal } from '../brain/api'
import {
  agentCanAnswer,
  connectStarterModel,
  goTo,
  sendToChiefOfStaff,
  stillOn,
  tellAgentWhoItIs,
  useAgents
} from '../hermes'
import { t } from '../i18n'
import { AGENT_FIELD } from '../screens/CharacterPicker'
import { STARTER_MODEL } from '../settings/keys'
import { type Company, staffApi } from '../staff/api'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { Mascot } from '../ui/mascots/Mascot'
import type { MascotName } from '../ui/mascots/names'

import { nextStep, STEPS } from './steps'
import { noteSetupDone, useSetupDone } from './useSetup'

const text = t.setup
const HOME = '/mission-control'
const WELCOME = '/welcome'
/** The engine's own page for the keys of every model provider it knows. */
const PROVIDER_KEYS = '/settings?tab=providers&pview=keys'

/** The first run: who the Owner is, a model to think with, and the Chief of Staff's first hello.
 *  Which step is shown follows from what the engine already holds, so a first run that was closed
 *  halfway opens again where it stopped. */
export function Welcome() {
  const done = useSetupDone()
  const { agents } = useAgents()
  const [names, setNames] = useState<Company | null>(null)
  const [modelReady, setModelReady] = useState<boolean | null>(null)
  const [checking, setChecking] = useState(false)
  const [unreadable, setUnreadable] = useState(false)
  const [attempt, setAttempt] = useState(0)
  // Set when this screen finished the first run itself: the conversation is about to open.
  const met = useRef(false)

  // An Owner who already has a Company has nothing to do here.
  useEffect(() => {
    if (done === true && !met.current) {
      goTo(HOME)
    }
  }, [done])

  const check = useCallback(() => {
    setChecking(true)
    // A check that fails is not a model that is connected.
    agentCanAnswer(CHIEF_OF_STAFF_ID)
      .catch(() => false)
      .then(ready => {
        setModelReady(ready)
        setChecking(false)
      })
  }, [])

  useEffect(() => {
    if (done !== false) {
      return
    }

    let alive = true

    setUnreadable(false)
    staffApi
      .company()
      .then(company => alive && setNames(company))
      .catch(() => alive && setUnreadable(true))
    check()

    return () => {
      alive = false
    }
  }, [done, attempt, check])

  if (done === true && !met.current) {
    return null
  }

  const chief = agents.find(agent => agent.id === CHIEF_OF_STAFF_ID)
  const chiefName = chief?.name ?? t.shell.roster.chiefOfStaff.name
  const mascot: MascotName = chief?.mascot ?? 'stella'

  if (unreadable) {
    return (
      <Page mascot={mascot}>
        <p className="text-body-lg font-semibold text-stop-ink" role="alert">
          {text.unreachable}
        </p>
        <Button onClick={() => setAttempt(count => count + 1)} size="md">
          {text.tryAgain}
        </Button>
      </Page>
    )
  }

  if (done === null || names === null || modelReady === null) {
    return (
      <Page mascot={mascot}>
        <p className="text-body-lg text-ink-soft" role="status">
          {text.loading}
        </p>
      </Page>
    )
  }

  const step = met.current ? 'meet' : nextStep({ company: names.name, owner: names.owner, modelReady, done: false })

  return (
    <Page mascot={mascot} step={step === 'done' ? undefined : STEPS.indexOf(step) + 1}>
      {step === 'you' && <You names={names} onSaved={setNames} />}
      {step === 'model' && <Model check={check} checking={checking} onConnected={() => setModelReady(true)} />}
      {step === 'meet' && <Meet met={met} name={chiefName} owner={names.owner} />}
    </Page>
  )
}

function Page({ children, mascot, step }: { children: ReactNode; mascot: MascotName; step?: number }) {
  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col items-center overflow-y-auto p-3 pl-1.5 text-ink">
      <div className="min-h-6 flex-1" />
      <Glass className="flex w-full max-w-[560px] shrink-0 flex-col items-start gap-4 px-9 pt-8 pb-7" level="hero">
        <div className="flex w-full items-end justify-between">
          <Mascot detail="full" mood="idle" name={mascot} size={84} />
          {step !== undefined && <span className="text-small font-bold text-ink-quiet">{text.step(step, STEPS.length)}</span>}
        </div>
        {children}
      </Glass>
      <div className="min-h-6 flex-[2]" />
    </div>
  )
}

function Title({ children, lead }: { children: string; lead: string }) {
  return (
    <div className="flex flex-col gap-1.5">
      <h1 className="font-display text-page font-semibold tracking-display">{children}</h1>
      <p className="text-lead text-ink-soft">{lead}</p>
    </div>
  )
}

/** Step 1: the Owner's name and the Company's name. Where the Agents email the Owner can wait. */
function You({ names, onSaved }: { names: Company; onSaved: (saved: Company) => void }) {
  const [owner, setOwner] = useState(names.owner)
  const [company, setCompany] = useState(names.name)
  const [email, setEmail] = useState(names.ownerEmail)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<null | string>(null)

  const submit = (event: FormEvent) => {
    event.preventDefault()

    if (saving) {
      return
    }

    if (!owner.trim() || !company.trim()) {
      setError(text.you.missing)

      return
    }

    setError(null)
    setSaving(true)
    staffApi
      .setCompany({ name: company.trim(), owner: owner.trim(), ownerEmail: email.trim() })
      .then(onSaved)
      // The engine says in words what it will not take, such as an address that is not one.
      .catch((refused: unknown) => {
        setError(refusal(refused) ?? text.you.failed)
        setSaving(false)
      })
  }

  const field = (label: string, value: string, change: (next: string) => void, extra: { autoFocus?: boolean; placeholder: string; type?: string }) => (
    <label className="flex flex-col gap-1.5">
      <span className="text-small font-bold">{label}</span>
      <input
        className={AGENT_FIELD}
        disabled={saving}
        maxLength={extra.type === 'email' ? 254 : 80}
        onChange={event => {
          change(event.target.value)
          setError(null)
        }}
        value={value}
        {...extra}
      />
    </label>
  )

  return (
    <>
      <Title lead={text.you.lead}>{text.you.title}</Title>
      <form className="flex w-full flex-col gap-3.5" noValidate onSubmit={submit}>
        {field(text.you.owner, owner, setOwner, { autoFocus: true, placeholder: text.you.ownerPlaceholder })}
        {field(text.you.company, company, setCompany, { placeholder: text.you.companyPlaceholder })}
        {field(text.you.email, email, setEmail, { placeholder: text.you.emailPlaceholder, type: 'email' })}
        <p className="text-small text-ink-quiet">{text.you.note}</p>
        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}
        <Button className="self-start" disabled={saving} size="lg" type="submit">
          {saving ? text.you.saving : text.you.continue}
        </Button>
      </form>
    </>
  )
}

/** Step 2: a model. One OpenRouter key connects it here; the key goes straight to the engine's own
 *  key store and is never kept by this screen. Any other provider is added on the engine's own
 *  page. There is no way on from here: the next step shows once the Chief of Staff can answer. */
function Model({ check, checking, onConnected }: { check: () => void; checking: boolean; onConnected: () => void }) {
  const [key, setKey] = useState('')
  const [connecting, setConnecting] = useState(false)
  const [error, setError] = useState<null | string>(null)

  const connect = (event: FormEvent) => {
    event.preventDefault()

    if (connecting || !key.trim()) {
      return
    }

    setError(null)
    setConnecting(true)
    connectStarterModel(key)
      .then(answers => {
        if (answers) {
          onConnected()
        } else {
          setError(text.model.noAnswer)
          setConnecting(false)
        }
      })
      // Whatever went wrong is not shown: the engine's own words could repeat the key.
      .catch((refused: unknown) => {
        const why = refused instanceof Error && refused.name === 'KeyNotTaken' ? (refused as { why?: string }).why : undefined

        setError(why === 'refused' ? text.model.refused : why === 'unchecked' ? text.model.unchecked : text.model.notSaved)
        setConnecting(false)
      })
  }

  return (
    <>
      <Title lead={text.model.lead}>{text.model.title}</Title>
      <p className="text-body-lg">{text.model.how}</p>
      <form className="flex w-full flex-col gap-2.5" noValidate onSubmit={connect}>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.model.key}</span>
          <input
            autoComplete="off"
            autoFocus
            className={AGENT_FIELD}
            disabled={connecting}
            onChange={event => {
              setKey(event.target.value)
              setError(null)
            }}
            placeholder={text.model.keyPlaceholder}
            spellCheck={false}
            type="password"
            value={key}
          />
        </label>
        <div className="flex flex-wrap items-center gap-3">
          <Button disabled={connecting} size="lg" type="submit">
            {connecting ? text.model.connecting : text.model.connect}
          </Button>
          <a className="text-body font-bold underline underline-offset-4" href={STARTER_MODEL.keysPage} rel="noreferrer" target="_blank">
            {text.model.getKey}
          </a>
        </div>
        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}
      </form>
      <p className="text-small text-ink-quiet">{text.model.note}</p>
      <div className="flex w-full flex-col gap-2.5 border-t border-ink/12 pt-4">
        <p className="text-small text-ink-soft">{text.model.other}</p>
        <div className="flex flex-wrap items-center gap-2.5">
          <Button onClick={() => goTo(PROVIDER_KEYS)} size="md" variant="outline">
            {text.model.openOther}
          </Button>
          <Button disabled={checking} onClick={check} size="md" variant="outline">
            {text.model.check}
          </Button>
          <span className="text-small font-semibold text-ink-soft" role="status">
            {checking ? text.model.checking : text.model.notYet}
          </span>
        </div>
      </div>
    </>
  )
}

/** Step 3: the Chief of Staff is told who it is and whose Company this is, the first run is
 *  marked done, and one hello goes into its conversation, which then opens. */
function Meet({ met, name, owner }: { met: { current: boolean }; name: string; owner: string }) {
  const [working, setWorking] = useState(false)
  const [failed, setFailed] = useState(false)

  const meet = async () => {
    if (working) {
      return
    }

    setWorking(true)
    setFailed(false)

    const fail = () => {
      setFailed(true)
      setWorking(false)
    }

    // Never said hello to before it knows its name: it would introduce itself as something else.
    if ((await tellAgentWhoItIs(CHIEF_OF_STAFF_ID)) === 'failed') {
      return fail()
    }

    try {
      if (!(await staffApi.setSetupDone(true))) {
        return fail()
      }
    } catch {
      return fail()
    }

    met.current = true
    noteSetupDone(true)
    // The conversation opens by itself. If the hello does not go, the Owner has been told and the
    // words are in the message box; only a conversation that never opened leaves this page behind.
    sendToChiefOfStaff(text.hello).catch(() => {
      if (stillOn(WELCOME)) {
        goTo(HOME)
      }
    })
  }

  return (
    <>
      <Title lead={text.meet.lead(name, owner)}>{text.meet.title(name)}</Title>
      <p className="text-small text-ink-quiet">{text.meet.note}</p>
      {failed && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {text.meet.failed(name)}
        </p>
      )}
      <Button disabled={working} onClick={() => void meet()} size="lg">
        {working ? text.meet.working : text.meet.hello(name)}
      </Button>
    </>
  )
}

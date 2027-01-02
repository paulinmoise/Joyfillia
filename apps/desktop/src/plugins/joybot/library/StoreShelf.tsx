// The Library's second shelf, "From other people" (stage 7, phase 14a; drawing JF-29). Every word from
// the store is shown as React text, never HTML. Nothing installs here without the Owner's own press: a
// plugin goes through the install sheet (stage 6's question), a Library item through "Add to" a
// Workspace after he has seen what it adds. Report it sends the item's id and his reason, nothing else.
import { type ReactNode, useEffect, useState } from 'react'

import { timedOut, type Workspace } from '../brain/api'
import { t } from '../i18n'
import { InstallSheet } from '../plugins/InstallSheet'
import { installLook } from '../plugins/sheetApi'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { Glass } from '../ui/components/Glass'
import { IconCheck, IconDoc, IconFolder, IconGrid, IconPicture, IconSparkle } from '../ui/components/icons'
import { MASCOT_NAMES } from '../ui/mascots/names'

import { AddQuestion } from './AddQuestion'
import { nextQuestion, NO_YES, type Question, type Yes } from './api'
import {
  type Refusal,
  refusalOf,
  STORE_KINDS,
  storeApi,
  type StoreCard,
  type StoreKind,
  type StoreLook,
  type StoreMaker,
  type StorePage
} from './storeApi'

const words = t.store

const ICONS: Record<StoreKind, typeof IconGrid> = {
  plugin: IconGrid,
  'starter-kit': IconFolder,
  'design-pack': IconPicture,
  'guided-session': IconSparkle,
  prompt: IconDoc
}

const tint = (id: string) =>
  AGENT_BG[
    MASCOT_NAMES[
      Array.from(id).reduce((sum, character) => sum + (character.codePointAt(0) ?? 0), 0) % MASCOT_NAMES.length
    ]
  ]

const priceWords = (card: StoreCard) => (card.price.kind === 'free' ? words.free : words.makerSite)

/** The shelf, given the page's search field and the Workspace an item would be added to. */
export function StoreShelf({ query, target }: { query: string; target: null | Workspace }) {
  const [kind, setKind] = useState<null | StoreKind>(null)
  const [listed, setListed] = useState<null | { items: StoreCard[]; leftOut: number }>(null)
  const [chosenId, setChosenId] = useState<null | string>(null)
  const [page, setPage] = useState<null | StorePage>(null)
  const [maker, setMaker] = useState<null | StoreMaker>(null)
  const [busy, setBusy] = useState(false)
  const [said, setSaid] = useState<string[]>([])
  const [refusal, setRefusal] = useState<null | Refusal>(null)
  const [looked, setLooked] = useState<null | StoreLook>(null)
  const [asked, setAsked] = useState<null | (Question & { workspaceId: number })>(null)
  // A yes about one Workspace's folder is never given to another's.
  const question = asked && asked.workspaceId === target?.id ? asked : null
  const [reporting, setReporting] = useState(false)

  const failed = (error: unknown) => {
    const refused = refusalOf(error)

    setRefusal(refused ?? { sentence: words.failed, findings: [] })
  }

  useEffect(() => {
    let current = true

    storeApi
      .items(query, kind)
      .then(found => current && setListed(found))
      .catch((error: unknown) => {
        if (current) {
          setListed({ items: [], leftOut: 0 })
          failed(error)
        }
      })

    return () => {
      current = false
    }
  }, [query, kind])

  useEffect(() => {
    let current = true

    setPage(null)

    if (chosenId) {
      storeApi
        .item(chosenId)
        .then(found => current && setPage(found))
        .catch((error: unknown) => current && failed(error))
    }

    return () => {
      current = false
    }
  }, [chosenId])

  const choose = (id: string) => {
    setMaker(null)
    setSaid([])
    setRefusal(null)
    setLooked(null)
    setAsked(null)
    setChosenId(id)
  }

  const openMaker = async (id: string) => {
    setRefusal(null)

    try {
      setMaker(await storeApi.maker(id))
    } catch (error) {
      failed(error)
    }
  }

  const install = async (item: StorePage) => {
    setAsked(null) // a yes is to what was looked at then, never to a new look
    setBusy(true)
    setSaid([])
    setRefusal(null)

    try {
      const found = await storeApi.look(item.id)

      if (!found) {
        setRefusal({ sentence: words.failed, findings: [] })
      } else {
        setLooked(found)
      }
    } catch (error) {
      failed(error)
    } finally {
      setBusy(false)
    }
  }

  const yes = async (shown: { staged: string; seen: string }) => {
    const name = looked?.item.name ?? ''

    setBusy(true)

    try {
      await installLook(shown)
      setLooked(null)
      setSaid([words.installed(name)])
    } catch (error) {
      failed(error)
      setLooked(null)
    } finally {
      setBusy(false)
    }
  }

  const add = async (said: Yes = NO_YES) => {
    if (!looked || looked.kind === 'plugin' || !target) {
      return
    }

    setBusy(true)

    // The first save may take minutes: its question stays, and says that it runs.
    if (!said.firstSave) {
      setAsked(null)
    }

    try {
      const { added } = await storeApi.add(looked.staged, target.id, said.replace, said.firstSave)

      setSaid([words.added(looked.item.name, target.name), ...(added.history ? [t.library.said.history] : [])])
      setAsked(null)
      setLooked(null)
    } catch (error) {
      const next = nextQuestion(error, said)

      setAsked(next && { ...next, workspaceId: target.id })

      if (!next) {
        if (said.firstSave && timedOut(error)) {
          setRefusal({ sentence: t.library.history.noAnswer, findings: [] })
        } else {
          failed(error)
        }

        setLooked(null)
      }
    } finally {
      setBusy(false)
    }
  }

  const items = listed?.items ?? []

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3.5">
      <div aria-label={t.library.chips} className="flex shrink-0 flex-wrap items-center gap-2" role="group">
        {([null, ...STORE_KINDS] as const).map(chip => (
          <button
            aria-pressed={kind === chip}
            className={cn(
              'h-10 rounded-full border-[1.5px] px-4 text-body font-semibold transition-colors',
              kind === chip ? 'border-ink bg-ink text-on-ink' : 'border-ink/15 hover:bg-ink/6'
            )}
            key={chip ?? 'all'}
            onClick={() => setKind(chip)}
            type="button"
          >
            {chip === null ? words.all : words.kinds[chip]}
          </button>
        ))}
      </div>

      {said.map(line => (
        <Notice key={line}>{line}</Notice>
      ))}
      {refusal && (
        <Notice>
          {refusal.sentence}
          {refusal.findings.length > 0 && (
            <span className="mt-1 block font-normal">
              {words.findings}
              <ul className="list-disc pl-5">
                {refusal.findings.map(finding => (
                  <li key={`${finding.path}:${finding.line}:${finding.sentence}`}>
                    {words.finding(finding.path, finding.line, finding.sentence)}
                  </li>
                ))}
              </ul>
            </span>
          )}
        </Notice>
      )}

      <div className="grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)_minmax(280px,380px)] gap-3.5">
        <Glass className="min-h-0 overflow-auto p-4">
          <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2 px-1">
            <h2 className="text-caption font-bold tracking-[0.12em] text-ink-quiet uppercase">
              {words.heading(kind ? words.kinds[kind] : null)}
            </h2>
            <p className="text-body text-ink-soft">{words.checkedNote}</p>
          </div>
          {listed === null ? (
            <p className="px-1 text-body-lg text-ink-soft" role="status">
              {words.loading}
            </p>
          ) : items.length === 0 ? (
            <p className="px-1 text-body-lg text-ink-soft" role="status">
              {words.empty}
            </p>
          ) : (
            <ul aria-label={words.others} className="grid grid-cols-[repeat(auto-fill,minmax(260px,1fr))] gap-3">
              {items.map(card => (
                <Card card={card} chosen={card.id === chosenId} key={card.id} onChoose={() => choose(card.id)} />
              ))}
            </ul>
          )}
          {listed !== null && listed.leftOut > 0 && (
            <p className="mt-3 px-1 text-body text-ink-soft">{words.leftOut(listed.leftOut)}</p>
          )}
        </Glass>

        <Glass className="flex min-h-0 flex-col overflow-auto p-5">
          {maker ? (
            <MakerPage maker={maker} onBack={() => setMaker(null)} onChoose={choose} />
          ) : page && page.id === chosenId ? (
            <ItemPage
              busy={busy}
              item={page}
              onInstall={() => void install(page)}
              onMaker={() => void openMaker(page.makerId)}
              onReport={() => setReporting(true)}
            />
          ) : (
            <p className="text-body-lg text-ink-soft">{words.choose}</p>
          )}
        </Glass>
      </div>

      {looked?.kind === 'plugin' && (
        <InstallSheet
          busy={busy}
          look={looked.look}
          onCancel={() => setLooked(null)}
          onInstall={shown => void yes(shown)}
        />
      )}
      {looked && looked.kind !== 'plugin' && (
        <Dialog className="w-[560px]" onClose={() => setLooked(null)} title={looked.item.name}>
          <WhatItAdds
            busy={busy}
            looked={looked}
            onAdd={() => void add(question?.yes)}
            onCancel={() => setLooked(null)}
            question={question}
            target={target}
          />
        </Dialog>
      )}
      {reporting && page && (
        <ReportDialog
          item={page}
          onClose={() => setReporting(false)}
          onSent={() => {
            setReporting(false)
            setSaid([words.reported])
          }}
        />
      )}
    </div>
  )
}

function Card({ card, chosen, onChoose }: { card: StoreCard; chosen: boolean; onChoose: () => void }) {
  const Icon = ICONS[card.kind]

  return (
    <li
      className={cn('rounded-group border', chosen ? 'border-white bg-white shadow-sm' : 'border-white/60 bg-white/35')}
    >
      <button className="flex w-full flex-col gap-2 p-3.5 text-left" onClick={onChoose} type="button">
        <span className="flex items-start gap-3">
          <span
            className={cn('flex size-10 shrink-0 items-center justify-center rounded-[11px] text-white', tint(card.id))}
          >
            <Icon size={18} />
          </span>
          <span className="flex min-w-0 flex-col">
            <span className="text-strong font-bold">{card.name}</span>
            <span className="text-body text-ink-soft">
              {words.kindOf[card.kind]} · {words.fromStore}
            </span>
          </span>
        </span>
        <span className="text-body">{card.line}</span>
        <span className="flex flex-wrap gap-1.5">
          {(card.reaches.length > 0 ? card.reaches : [words.reachesNothing]).map(reach => (
            <Tag key={reach}>{reach}</Tag>
          ))}
        </span>
        <span className="mt-1 flex items-center justify-between border-t border-ink/10 pt-2 text-body">
          <span className="font-bold">{priceWords(card)}</span>
          <span className="flex items-center gap-1 text-ink-soft">
            <IconCheck size={14} />
            {words.checked}
          </span>
        </span>
      </button>
    </li>
  )
}

function ItemPage({
  item,
  busy,
  onInstall,
  onMaker,
  onReport
}: {
  item: StorePage
  busy: boolean
  onInstall: () => void
  onMaker: () => void
  onReport: () => void
}) {
  const Icon = ICONS[item.kind]

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-4">
      <div className="flex items-start gap-4">
        <span
          className={cn(
            'flex size-[64px] shrink-0 items-center justify-center rounded-[16px] text-white',
            tint(item.id)
          )}
        >
          <Icon size={28} />
        </span>
        <div className="min-w-0">
          <h2 className="font-display text-[26px] leading-8 font-semibold tracking-title">{item.name}</h2>
          <p className="text-body-lg text-ink-soft">
            {words.kindOf[item.kind]} ·{' '}
            <button className="underline" onClick={onMaker} type="button">
              {words.fromStoreBy(item.makerName)}
            </button>
          </p>
          <p className="flex items-center gap-1 text-body-lg">
            <strong>{priceWords(item)}</strong>
            {item.price.kind === 'maker_site' && <span className="text-ink-soft">({item.price.host})</span>}
            <span className="text-ink-soft"> · </span>
            <IconCheck size={14} />
            <span className="text-ink-soft">{words.checked}</span>
          </p>
        </div>
      </div>
      <p className="text-body-lg">{item.line}</p>
      <Part title={words.canReach}>
        <ul className="flex flex-col gap-1.5 text-body">
          {(item.reaches.length > 0 ? item.reaches : [words.reachesNothing]).map(reach => (
            <li key={reach}>· {reach}</li>
          ))}
        </ul>
      </Part>
      <Part title={words.versions}>
        <ul className="flex flex-col gap-1.5 text-body">
          {item.versions.map(version => (
            <li key={version}>{words.version(version)}</li>
          ))}
        </ul>
        <button className="self-start text-body underline" onClick={onMaker} type="button">
          {words.makersPage}
        </button>
      </Part>
      <div className="mt-auto flex flex-wrap gap-2 pt-2">
        <Button disabled={busy} onClick={onInstall} size="lg">
          {busy ? words.opening : words.install}
        </Button>
        <Button onClick={onReport} size="lg" variant="outline">
          {words.report}
        </Button>
      </div>
    </div>
  )
}

function MakerPage({
  maker,
  onBack,
  onChoose
}: {
  maker: StoreMaker
  onBack: () => void
  onChoose: (id: string) => void
}) {
  return (
    <div className="flex min-h-0 flex-1 flex-col gap-4">
      <button className="self-start text-body underline" onClick={onBack} type="button">
        {words.backToItem}
      </button>
      <h2 className="font-display text-[26px] leading-8 font-semibold tracking-title">{maker.name}</h2>
      {maker.about && <p className="text-body-lg whitespace-pre-line">{maker.about}</p>}
      <Part title={words.itemsBy(maker.name)}>
        <ul className="flex flex-col gap-2">
          {maker.items.map(card => (
            <Card card={card} chosen={false} key={card.id} onChoose={() => onChoose(card.id)} />
          ))}
        </ul>
        {maker.leftOut > 0 && <p className="text-body text-ink-soft">{words.leftOut(maker.leftOut)}</p>}
      </Part>
    </div>
  )
}

function WhatItAdds({
  looked,
  target,
  busy,
  question,
  onAdd,
  onCancel
}: {
  looked: Exclude<StoreLook, { kind: 'plugin' }>
  target: null | Workspace
  busy: boolean
  question: null | Question
  /** The press that adds it, which is also the yes to an open question. */
  onAdd: () => void
  onCancel: () => void
}) {
  const { adds } = looked

  return (
    <div className="flex flex-col gap-4">
      {!target ? (
        <p className="text-body-lg">{words.pickWorkspace}</p>
      ) : !target.folder ? (
        <p className="text-body-lg">{words.needsFolder}</p>
      ) : (
        <p className="text-body-lg font-semibold">{words.willAdd(target.name)}</p>
      )}
      {adds.adds.length > 0 && (
        <Part title={words.addsFiles}>
          <ul className="flex flex-col gap-1.5 font-mono text-body">
            {adds.adds.map(path => (
              <li key={path}>{path}</li>
            ))}
          </ul>
        </Part>
      )}
      {adds.prompts.length > 0 && (
        <Part title={words.addsPrompts}>
          <ul className="flex flex-col gap-1.5 text-body">
            {adds.prompts.map(prompt => (
              <li key={prompt.name}>
                <strong>{prompt.name}</strong>: {prompt.words}
              </li>
            ))}
          </ul>
        </Part>
      )}
      {adds.steps.length > 0 && (
        <Part title={words.addsSteps}>
          <ol className="flex list-decimal flex-col gap-1.5 pl-5 text-body">
            {adds.steps.map(step => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </Part>
      )}
      {(adds.instruction || looked.follows.length > 0) && (
        <Part title={words.follows}>
          {adds.instruction && (
            <>
              <h4 className="text-body font-bold">{words.instruction}</h4>
              <pre className="max-h-60 overflow-auto rounded-field bg-ink/5 p-3 font-sans text-body whitespace-pre-wrap">
                {adds.instruction}
              </pre>
            </>
          )}
          {looked.follows.map(file => (
            <div className="flex flex-col gap-1" key={file.path}>
              <h4 className="font-mono text-body font-bold">{file.path}</h4>
              <pre className="max-h-60 overflow-auto rounded-field bg-ink/5 p-3 font-sans text-body whitespace-pre-wrap">
                {file.text}
              </pre>
            </div>
          ))}
        </Part>
      )}
      {question?.about === 'replace' && <p className="text-body font-semibold">{question.sentence}</p>}
      {question?.about === 'history' ? (
        <AddQuestion busy={busy} name={looked.item.name} onNo={onCancel} onYes={onAdd} />
      ) : (
        <div className="flex justify-end gap-2">
          <Button onClick={onCancel} variant="outline">
            {words.notNow}
          </Button>
          {target?.folder && (
            <Button disabled={busy} onClick={onAdd}>
              {words.addTo(target.name)}
            </Button>
          )}
        </div>
      )}
    </div>
  )
}

function ReportDialog({ item, onClose, onSent }: { item: StorePage; onClose: () => void; onSent: () => void }) {
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [refused, setRefused] = useState<null | string>(null)

  const send = async () => {
    setBusy(true)
    setRefused(null)

    try {
      await storeApi.report(item.id, reason)
      onSent()
    } catch (error) {
      setRefused(refusalOf(error)?.sentence ?? words.failed)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog className="w-[520px]" onClose={onClose} title={words.reportTitle(item.name)}>
      <div className="flex flex-col gap-3">
        <label className="flex flex-col gap-2 text-body font-semibold">
          {words.reportWhy}
          <textarea
            className="glass-field min-h-[96px] rounded-field p-3 font-normal"
            maxLength={500}
            onChange={event => setReason(event.target.value)}
            value={reason}
          />
        </label>
        <p className="text-body text-ink-soft">{words.reportNote}</p>
        {refused && <p className="text-body font-semibold">{refused}</p>}
        <div className="flex justify-end gap-2">
          <Button onClick={onClose} variant="outline">
            {words.reportCancel}
          </Button>
          <Button disabled={busy || !reason.trim()} onClick={() => void send()}>
            {words.reportSend}
          </Button>
        </div>
      </div>
    </Dialog>
  )
}

function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-2 border-t border-ink/10 pt-3">
      <h3 className="text-strong font-bold">{title}</h3>
      {children}
    </section>
  )
}

function Notice({ children }: { children: ReactNode }) {
  return (
    <div
      className="shrink-0 self-start rounded-field border border-white/70 bg-white/50 px-4 py-2.5 text-body font-semibold text-ink-soft"
      role="status"
    >
      {children}
    </div>
  )
}

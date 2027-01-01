import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// ── what the engine's app really does to a first message ─────────────────────
// `host.composer.submit` is the engine app's (apps/desktop/src/sdk/composer.ts:123). It is not called
// here: plugins may not import it. This models, step by step, what the app does to the text from that
// call until it is sent, as read in the app's code on 24 November 2026. Change it when that code changes.

// apps/desktop/src/lib/composer-input-sanitize.ts:8-74, `sanitizeComposerInput`, as written there.
function sanitizeComposerInput(text: string): string {
  if (!text) {
    return text
  }

  let cleaned = text
    .replaceAll('\u001b[200~', '')
    .replaceAll('\u001b[201~', '')
    .replace(/\^\[\[200~/g, '')
    .replace(/\^\[\[201~/g, '')

  cleaned = cleaned.replace(/(^|[\s\n>:\])])\[200~/g, '$1')
  cleaned = cleaned.replace(/\[201~(?=$|[\s\n<[():;.,!?])/g, '')
  cleaned = cleaned.replace(/(^|[\s\n>:\])])00~/g, '$1')
  cleaned = cleaned.replace(/01~(?=$|[\s\n<[():;.,!?])/g, '')

  const marker = '~[[e'
  let index = cleaned.length
  let repeats = 0

  while (index >= marker.length && cleaned.slice(index - marker.length, index) === marker) {
    repeats += 1
    index -= marker.length
  }

  if (repeats < 4) {
    return cleaned
  }

  let start = index

  if (start >= 2 && cleaned.slice(start - 2, start) === '[e') {
    start -= 2
  } else if (start >= 1 && cleaned[start - 1] === '[') {
    start -= 1
  }

  return cleaned.slice(0, start)
}

/** The message the app sends for `text`, or null when it sends none (nothing, or a command run instead). */
function hostSends(text: string): null | string {
  // apps/desktop/src/app/chat/composer/focus.ts:611-615: `requestComposerSubmit` trims; nothing left, nothing sent.
  const trimmed = text.trim()

  if (!trimmed) {
    return null
  }

  // app/chat/composer/hooks/use-composer-submit.ts:259: a new Session is not busy, so the text goes to `onSubmit`,
  // app/session/hooks/use-prompt-actions/index.ts:699-716: sanitized and trimmed, and a text that starts with a
  // `/word` (lib/chat-runtime.ts:328-347, after any `@x:` lines; packages/shared/src/slash.ts:11) runs as a command.
  let head = sanitizeComposerInput(trimmed).trim()

  for (let next = head.replace(/^@[a-z][a-z0-9-]*:[^\n]*\n?/i, ''); next !== head; next = head.replace(/^@[a-z][a-z0-9-]*:[^\n]*\n?/i, '')) {
    head = next
  }

  if (/^\/[^\s/]*(?:\s|$)/.test(head.trimStart())) {
    return null
  }

  // app/session/hooks/use-prompt-actions/submit.ts:260-271 and store/composer.ts:792: an `@terminal:` chip is
  // frozen into a fence, or the send refused when, as in a new Session, no selection holds it.
  if (/@terminal:(`[^`\n]+`|"[^"\n]+"|'[^'\n]+'|\S+)/.test(trimmed)) {
    return null
  }

  // submit.ts:279 and 1069: sanitized and trimmed again; with no attachments that is the text sent.
  return sanitizeComposerInput(trimmed).trim()
}

const h = vi.hoisted(() => ({
  setDraft: vi.fn(async () => true),
  submit: vi.fn((_session: null | string, _text: string) => true),
  sent: [] as (null | string)[],
  notify: vi.fn(),
  writeText: vi.fn(async () => {}),
  startSession: vi.fn(async (): Promise<null | string> => null)
}))

vi.mock('@hermes/plugin-sdk', () => ({
  host: { composer: { setDraft: h.setDraft, submit: h.submit }, notify: h.notify }
}))
vi.mock('../hermes', () => ({ startSession: h.startSession }))
vi.mock('../prompts/usePrompts', () => ({ useWorkspaceOfFolder: () => undefined, useWorkspacePrompts: () => [] }))

import { guidedOf, type LibraryItem } from '../library/api'
import { setLooks } from '../looks'

import { forgetGuided, startGuided } from './GuidedSession'
import { NewSession } from './NewSession'

/** Spaces at both ends, a Windows line break, blank lines, markup and letters beyond Latin. The app trims
 *  the ends; every other character is sent as it is. */
const INSTRUCTION =
  '  You are guiding the Owner through planning a launch week.\r\nAsk one question at a time.\n\n\n<b>Not markup</b> & "quotes" — 一次一个问题。  '

/** What the app sends of it: the same, but for the spaces at its two ends (focus.ts:611). */
const SENT = 'You are guiding the Owner through planning a launch week.\r\nAsk one question at a time.\n\n\n<b>Not markup</b> & "quotes" — 一次一个问题。'

const ITEM: LibraryItem = {
  id: 'plan-a-launch-week',
  kind: 'guided',
  name: 'Plan a launch week',
  line: 'A few questions, then a plan of seven days written into your folder.',
  adds: [],
  skills: [],
  prompts: [],
  steps: ['What you are launching, and when.', 'Who it is for.', 'Seven days of work, one line each.', 'The plan, saved as notes/Launch week.md.'],
  instruction: INSTRUCTION
}

const DRAFT = { agentId: 'keza', folder: 'D:\\cakes' }

async function opened(item: LibraryItem = ITEM) {
  setLooks({ keza: { name: 'Frank', mascot: 'frank' } })
  await startGuided(item, DRAFT.agentId, DRAFT.folder)

  return render(<NewSession draft={DRAFT} />)
}

const showInstruction = () => fireEvent.click(screen.getByRole('button', { name: 'Show the exact instruction' }))

beforeEach(() => {
  // The app's submit, as modelled above: claimed when the trimmed text is not empty; what it sends is kept.
  h.submit.mockImplementation((_session, text) => {
    h.sent.push(hostSends(text))

    return text.trim() !== ''
  })
})

afterEach(() => {
  cleanup()
  forgetGuided()
  vi.clearAllMocks()
  h.sent.length = 0
  setLooks({})
})

describe('what a guided item gives the screen', () => {
  it('gives the name, the line, the steps and the instruction of a guided item, the instruction as the app sends it', () => {
    expect(guidedOf(ITEM)).toEqual({ id: ITEM.id, name: ITEM.name, line: ITEM.line, steps: ITEM.steps, instruction: SENT })
  })

  // Review 191, finding 10: the app runs a leading `/word` as a command, takes paste markers out, and the
  // engine replaces an `@file:`, `@url:`, `@diff`… by what it names. What it would not send as shown is not offered.
  it.each([
    '/clear and then plan a launch week',
    '  /plan a launch week',
    '@note: first\n/clear',
    'Plan it [200~now',
    'Read @file:notes/Prices.md first',
    'Look at @url:https://example.test and @diff',
    'Paste @terminal:shell here'
  ])('gives nothing for an instruction the app would not send as shown: %j', instruction => {
    expect(guidedOf({ ...ITEM, instruction })).toBeNull()
  })

  it('gives nothing for an item that is not plainly a guided Session', () => {
    expect(guidedOf({ ...ITEM, kind: 'prompt' })).toBeNull()
    expect(guidedOf({ ...ITEM, instruction: null })).toBeNull()
    expect(guidedOf({ ...ITEM, instruction: ' \n ' })).toBeNull()
    expect(guidedOf({ ...ITEM, steps: [] })).toBeNull()
  })
})

describe('a guided Session before it starts', () => {
  it('shows the title, the line and the steps in place of the question', async () => {
    await opened()

    expect(screen.getByRole('heading', { name: 'Plan a launch week' })).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'What should we make?' })).toBeNull()
    expect(screen.getByText(/^A guided Session with Frank\./)).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'The steps' })).toBeTruthy()
    expect(screen.getAllByRole('listitem').map(step => step.textContent)).toEqual(ITEM.steps)
    expect(screen.getByText('Starting sends the instruction above as your first message.')).toBeTruthy()
  })

  it('shows every word of the instruction as text, never as markup, when asked', async () => {
    const { container } = await opened()
    const link = screen.getByRole('button', { name: 'Show the exact instruction' })

    expect(link.getAttribute('aria-expanded')).toBe('false')
    expect(screen.queryByTestId('guided-instruction')).toBeNull()

    showInstruction()

    expect(link.getAttribute('aria-expanded')).toBe('true')
    expect(screen.getByTestId('guided-instruction').textContent).toBe(SENT)
    expect(container.querySelector('b')).toBeNull()
    expect(screen.getByText('These are all the words this guided Session gives Frank. As in every Session, Frank also has what the Brain and the folder say.')).toBeTruthy()
  })

  it('sends what "Show the exact instruction" shows, byte for byte, as the app really sends it', async () => {
    await opened()
    showInstruction()
    const shown = screen.getByTestId('guided-instruction').textContent ?? ''

    fireEvent.click(screen.getByRole('button', { name: 'Start' }))

    expect(h.submit).toHaveBeenCalledTimes(1)
    expect(h.sent).toHaveLength(1)
    expect(new TextEncoder().encode(h.sent[0] ?? '')).toEqual(new TextEncoder().encode(shown))
    expect(h.setDraft).not.toHaveBeenCalled()
  })

  // Brief 140: on a window 1300 by 870 the message box, laid over the bottom of the thread, covered Start.
  // jsdom lays nothing out, so the test reads the rule that keeps it clear: the engine's own opening gets
  // `padding-bottom: var(--composer-measured-height)` (styles.css, [data-slot='aui_intro']), and the
  // guided page drawn in its place must leave the same room under its last button, inside the scroll
  // container, so scrolling brings Start, Copy and "Change it first" above the box.
  it('leaves room for the message box under Start, Copy and "Change it first", inside what scrolls', async () => {
    setLooks({ keza: { name: 'Frank', mascot: 'frank' } })
    await startGuided(ITEM, DRAFT.agentId, DRAFT.folder)

    const { container } = render(
      <div className="size-full overflow-y-auto" data-slot="aui_thread-viewport">
        <div className="flex min-h-0 w-full flex-col items-center justify-center pt-[var(--composer-measured-height)]">
          <NewSession draft={DRAFT} />
        </div>
      </div>
    )

    showInstruction()

    const page = container.querySelector('[data-slot="joybot-guided-session"]') as HTMLElement
    expect(page.closest('[data-slot="aui_thread-viewport"]')).toBeTruthy()
    expect(page.className.split(/\s+/)).toContain('pb-[var(--composer-measured-height)]')

    for (const name of ['Start', 'Copy', 'Change it first']) {
      expect(page.contains(screen.getByRole('button', { name }))).toBe(true)
    }
  })

  it('says so and stays, when the message box does not take the instruction', async () => {
    h.submit.mockReturnValueOnce(false)
    await opened()

    fireEvent.click(screen.getByRole('button', { name: 'Start' }))

    expect(h.notify).toHaveBeenCalledWith(expect.objectContaining({ kind: 'error' }))
    expect(screen.getByRole('heading', { name: 'Plan a launch week' })).toBeTruthy()
  })

  it('puts the instruction in the message box on "Change it first", sends nothing, and turns into an ordinary Session', async () => {
    await opened()
    showInstruction()

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Change it first' }))
    })

    expect(h.setDraft).toHaveBeenCalledWith(null, SENT)
    expect(h.submit).not.toHaveBeenCalled()
    expect(screen.getByRole('heading', { name: 'What should we make?' })).toBeTruthy()
  })

  it('copies the instruction unchanged, and sends nothing', async () => {
    Object.assign(navigator, { clipboard: { writeText: h.writeText } })
    await opened()
    showInstruction()

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Copy' }))
    })

    expect(h.writeText).toHaveBeenCalledWith(SENT)
    expect(h.submit).not.toHaveBeenCalled()
    expect(h.setDraft).not.toHaveBeenCalled()
  })
})

describe('starting a guided Session', () => {
  it('opens a new Session in that folder with that Agent', async () => {
    await startGuided(ITEM, 'keza', 'D:\\cakes')

    expect(h.startSession).toHaveBeenCalledWith('keza', 'D:\\cakes')
  })

  it("keeps nothing guided when Free's limit refuses the Session, and gives its sentence", async () => {
    h.startSession.mockResolvedValueOnce('Free keeps three Sessions open.')

    expect(await startGuided(ITEM, 'keza', 'D:\\cakes')).toBe('Free keeps three Sessions open.')
    render(<NewSession draft={DRAFT} />)
    expect(screen.getByRole('heading', { name: 'What should we make?' })).toBeTruthy()
  })

  it('opens nothing for an item that is not plainly a guided Session', async () => {
    expect(await startGuided({ ...ITEM, instruction: '' }, 'keza', 'D:\\cakes')).not.toBeNull()
    expect(h.startSession).not.toHaveBeenCalled()
  })

  it('shows the guided Session only in the folder and with the Agent it was started for', async () => {
    await startGuided(ITEM, 'keza', 'D:\\cakes')

    render(<NewSession draft={{ agentId: 'keza', folder: 'D:\\bread' }} />)
    expect(screen.getByRole('heading', { name: 'What should we make?' })).toBeTruthy()

    cleanup()
    render(<NewSession draft={{ agentId: 'teta', folder: 'D:\\cakes' }} />)
    expect(screen.getByRole('heading', { name: 'What should we make?' })).toBeTruthy()
  })
})

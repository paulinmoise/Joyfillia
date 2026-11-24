import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({
  setDraft: vi.fn(async () => true),
  submit: vi.fn(() => true),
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

/** Spaces at both ends, a Windows line break, blank lines, markup and letters beyond Latin: all of it is sent as it is. */
const INSTRUCTION =
  '  You are guiding the Owner through planning a launch week.\r\nAsk one question at a time.\n\n\n<b>Not markup</b> & "quotes" — 一次一个问题。  '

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

afterEach(() => {
  cleanup()
  forgetGuided()
  vi.clearAllMocks()
  setLooks({})
})

describe('what a guided item gives the screen', () => {
  it('gives the name, the line, the steps and the instruction of a guided item, the instruction unchanged', () => {
    expect(guidedOf(ITEM)).toEqual({ id: ITEM.id, name: ITEM.name, line: ITEM.line, steps: ITEM.steps, instruction: INSTRUCTION })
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
    expect(screen.getByTestId('guided-instruction').textContent).toBe(INSTRUCTION)
    expect(container.querySelector('b')).toBeNull()
    expect(screen.getByText('This is every word Frank is given. Nothing else is added.')).toBeTruthy()
  })

  it('sends the instruction, byte for byte, as the first message on Start', async () => {
    await opened()

    fireEvent.click(screen.getByRole('button', { name: 'Start' }))

    expect(h.submit).toHaveBeenCalledTimes(1)
    const sent = (h.submit.mock.calls[0] as unknown as [null, string])[1]
    expect(new TextEncoder().encode(sent)).toEqual(new TextEncoder().encode(INSTRUCTION))
    expect(h.submit).toHaveBeenCalledWith(null, INSTRUCTION)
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

    expect(h.setDraft).toHaveBeenCalledWith(null, INSTRUCTION)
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

    expect(h.writeText).toHaveBeenCalledWith(INSTRUCTION)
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

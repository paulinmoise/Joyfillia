import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ request: vi.fn(), call: vi.fn(), think: vi.fn(), plans: vi.fn(), setThinks: vi.fn(), navigate: vi.fn(), loosen: vi.fn() }))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')
  const focusedStoredSessionId = atom<null | string>(null)
  const level = atom('medium')
  const focusedUsage = atom<null | { context_percent?: number }>(null)

  return {
    useValue: useStore,
    host: { state: { focusedStoredSessionId, focusedUsage }, request: world.request, navigate: world.navigate, thinking: { level, set: world.think } }
  }
})

vi.mock('../brain/api', () => ({ call: world.call }))
vi.mock('../plans/api', () => ({ plansApi: { plans: world.plans, setThinks: world.setThinks } }))

import { host } from '@hermes/plugin-sdk'

import { setSessionSpeakers, setSpeakers } from '../conversations'
import { setDraftSession } from '../draft'
import { NotLoosened } from '../loosen'

import { AsksFirst, readAsks, thinksLevel, writeAsks } from './AsksFirst'

const focused = host.state.focusedStoredSessionId as unknown as { set: (id: null | string) => void }
const engineLevel = host.thinking.level as unknown as { set: (level: string) => void }
const usage = host.state.focusedUsage as unknown as { set: (usage: null | { context_percent?: number }) => void }

/** What the engine says of commands, and whether the Brain says the Agent reads only. */
const answers = (value: unknown, readsOnly = false) => {
  world.request.mockImplementation(async (method: string) => (method === 'config.get' ? { value } : { value: 'ok' }))
  world.call.mockImplementation(async (_path: string, opts?: { method?: string }) => (opts?.method ? {} : { reads_only: readsOnly }))
}

/** How Frank thinks, and whether the plan can be used right now. */
const thinking = (on: 'key' | 'plan', usable = true) =>
  world.plans.mockResolvedValue({
    chat: { installed: true, signedIn: usable, off: false },
    agents: { frank: { on, model: on === 'plan' ? 'gpt-5.5' : 'z-ai/glm-5.3-flash', provider: 'x' } }
  })

/** Main's answer to a freer choice (electron/setting-door.ts), given when the test says. */
const mainAnswers = () => {
  let give: (answer: string) => void = () => {}

  world.loosen.mockImplementation(() => new Promise(resolve => { give = resolve }))

  return (answer: string) => give(answer)
}

beforeEach(() => {
  answers('manual')
  ;(window as unknown as { hermesDesktop?: unknown }).hermesDesktop = { askToLoosen: world.loosen }
  // Not known, until a test says: the chip for it is then left out.
  world.plans.mockRejectedValue(new Error('not asked'))
  world.setThinks.mockResolvedValue(undefined)
  world.think.mockResolvedValue(undefined)
  setSpeakers({ 'c-frank': { id: 'frank', name: 'Frank' } })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  focused.set(null)
  engineLevel.set('medium')
  usage.set(null)
  setSpeakers({})
  setSessionSpeakers({})
  setDraftSession(null)
  delete (window as unknown as { hermesDesktop?: unknown }).hermesDesktop
})

describe('reading and writing how much an Agent asks', () => {
  it("asks the engine for that Agent's setting, and for the first Agent without a name", async () => {
    answers('smart')

    expect(await readAsks('frank')).toBe('smart')
    expect(world.request).toHaveBeenLastCalledWith('config.get', { key: 'approvals.mode', profile: 'frank' })
    expect(world.call).toHaveBeenLastCalledWith('/agents/frank/reads-only')

    await readAsks('default')
    expect(world.request).toHaveBeenLastCalledWith('config.get', { key: 'approvals.mode' })
  })

  // Brief 304, send-back 1 (review 310, finding 3). Replaces "reads anything it does not know as the careful setting":
  // the engine's "off", or anything it does not know, asks less than "Changes freely", so it is never shown as "Asks
  // first". With no word of its own, it shows as the freest one the chip has.
  it('reads only "manual", exactly, as Asks first; anything else as Changes freely, never Asks first', async () => {
    answers('manual')
    expect(await readAsks('frank')).toBe('manual')

    for (const value of ['smart', 'off', 'Manual', 'MANUAL', '', undefined, 42]) {
      answers(value)
      expect(await readAsks('frank')).toBe('smart')
    }
  })

  it('reads an Agent the Brain holds to reading as read only, whatever the engine says of commands', async () => {
    answers('smart', true)

    expect(await readAsks('frank')).toBe('reads')
  })

  it("shows the engine's own setting when the Brain cannot be asked", async () => {
    answers('smart')
    world.call.mockRejectedValue(new Error('unreachable'))

    expect(await readAsks('frank')).toBe('smart')
  })

  // Brief 304, slice 2. Replaces "writes a setting for commands to the engine, and takes read only back" (writeAsks wrote
  // "smart" and took read only back): only the careful level is written from the window, and read only never taken back.
  it('writes only the careful setting for commands, and never takes read only back', async () => {
    await writeAsks('frank', 'manual')

    expect(world.request).toHaveBeenCalledTimes(1)
    expect(world.request).toHaveBeenLastCalledWith('config.set', { key: 'approvals.mode', value: 'manual', profile: 'frank' })
    expect(world.call).not.toHaveBeenCalled()
  })

  it('writes read only to the Brain, with the careful setting for commands under it', async () => {
    await writeAsks('frank', 'reads')

    expect(world.request).toHaveBeenLastCalledWith('config.set', { key: 'approvals.mode', value: 'manual', profile: 'frank' })
    expect(world.call).toHaveBeenLastCalledWith('/agents/frank/reads-only', { method: 'PUT', body: { reads_only: true } })
  })
})

describe('how hard an Agent thinks', () => {
  it("shows each of the engine's steps as the nearest of three", () => {
    expect(['none', 'minimal', 'low'].map(thinksLevel)).toEqual(['low', 'low', 'low'])
    expect(['medium', '', 'something new'].map(thinksLevel)).toEqual(['medium', 'medium', 'medium'])
    expect(['high', 'xhigh', 'max', 'ULTRA'].map(thinksLevel)).toEqual(['high', 'high', 'high', 'high'])
  })
})

describe('the chips under the message box', () => {
  it('are nothing while the Agent of the conversation is not known', async () => {
    focused.set('some-other-chat')
    const { container } = render(<AsksFirst />)

    await waitFor(() => expect(container.firstElementChild).toBeNull())
    expect(world.request).not.toHaveBeenCalled()
  })

  it('say how much the Agent of this conversation asks, and how hard it thinks', async () => {
    engineLevel.set('high')
    focused.set('c-frank')
    render(<AsksFirst />)

    expect(await screen.findByRole('button', { name: 'Asks first' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Thinks hard' })).toBeTruthy()
  })

  it('work for a Session that was just started, by the Agent it was started with', async () => {
    answers('smart')
    setDraftSession({ agentId: 'teta', folder: 'D:\\cakes' })
    render(<AsksFirst />)

    expect(await screen.findByRole('button', { name: 'Changes freely' })).toBeTruthy()
    expect(world.request).toHaveBeenCalledWith('config.get', { key: 'approvals.mode', profile: 'teta' })
  })

  it('offer the three settings from the freest to read only, say whose setting it is, and never offer "never ask"', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))

    expect(screen.getAllByRole('menuitemradio').map(item => item.textContent?.split('It ')[0])).toEqual(['Changes freely', 'Asks first', 'Reads only'])
    expect(screen.getAllByRole('menuitemradio').map(item => item.getAttribute('aria-checked'))).toEqual(['false', 'true', 'false'])
    expect(screen.getByText(/in all its conversations/)).toBeTruthy()
    expect(screen.getByRole('menu').textContent ?? '').not.toMatch(/never ask|without asking/i)
  })

  it('"Asks first" says what happens: it asks before a risky command or one that leaves the folder', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))

    const item = screen.getByRole('menuitemradio', { name: /Asks first/ })

    expect(item.textContent).toContain('It asks you before a command that looks risky or that leaves your folder')
    expect(item.textContent).not.toContain('every command')
  })

  // Brief 304, slice 3 (the ledger, 7 December 2026, item 4): the hint says what the level does. Was "It asks you only
  // before a command that looks risky", which left out that its model, not the person, judges those commands.
  it('"Changes freely" says what it does: it asks before it sends something or works outside its folder; its model judges the rest', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))

    const item = screen.getByRole('menuitemradio', { name: /Changes freely/ })

    expect(item.textContent).toContain('It asks you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you.')
  })

  // Brief 304, slice 2. Replaces "change the setting, show it at once and close the menu" (Changes freely written from the
  // window and shown at once): a freer level is asked of main, and shown only once main says it changed.
  it('ask main for a freer level, keep the level shown until it is answered in Joyfillia\'s window, then show it', async () => {
    const give = mainAnswers()

    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Changes freely/ }))

    expect(screen.queryByRole('menu')).toBeNull()
    expect(world.loosen).toHaveBeenCalledWith({ kind: 'level', agentId: 'frank', to: 'smart' })
    expect(screen.getByRole('button', { name: 'Asks first' })).toBeTruthy()
    expect(screen.getByRole('status').textContent).toBe("Answer in Joyfillia's window to change this.")
    expect(world.request).not.toHaveBeenCalledWith('config.set', expect.anything())

    answers('smart')
    give('changed')

    expect(await screen.findByRole('button', { name: 'Changes freely' })).toBeTruthy()
    expect(screen.queryByRole('status')).toBeNull()
    expect(world.request).not.toHaveBeenCalledWith('config.set', expect.anything())
  })

  it('keep the level and say nothing more when the person does not change it', async () => {
    const give = mainAnswers()

    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Changes freely/ }))
    give('kept')

    await waitFor(() => expect(screen.queryByRole('status')).toBeNull())
    expect(screen.getByRole('button', { name: 'Asks first' })).toBeTruthy()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  // Brief 304, send-back 1 (review 310, finding 4): before, a yes whose level moved meanwhile was 'kept', and the chip
  // said nothing after "Change it".
  it('says so when the level was changed somewhere else while the person answered', async () => {
    const give = mainAnswers()

    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Changes freely/ }))
    give('moved')

    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('Nothing was changed: the level was changed somewhere else while you were answering. Choose again.'))
    expect(screen.getByRole('button', { name: 'Asks first' })).toBeTruthy()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('ask main to take read only back, and write a more careful level itself', async () => {
    mainAnswers()
    answers('smart', true)
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Reads only' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Asks first/ }))

    expect(world.loosen).toHaveBeenCalledWith({ kind: 'level', agentId: 'frank', to: 'manual' })
    cleanup()
    vi.clearAllMocks()

    answers('smart')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Changes freely' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Asks first/ }))

    expect(screen.getByRole('button', { name: 'Asks first' })).toBeTruthy()
    await waitFor(() => expect(world.request).toHaveBeenCalledWith('config.set', { key: 'approvals.mode', value: 'manual', profile: 'frank' }))
    expect(world.loosen).not.toHaveBeenCalled()
    expect(world.call).not.toHaveBeenCalledWith(expect.anything(), expect.objectContaining({ method: 'PUT' }))
  })

  it('set an Agent to read only', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Reads only/ }))

    expect(screen.getByRole('button', { name: 'Reads only' })).toBeTruthy()
    await waitFor(() => expect(world.call).toHaveBeenCalledWith('/agents/frank/reads-only', { method: 'PUT', body: { reads_only: true } }))
  })

  // Brief 304, slice 2. Replaces "go back and say so when the change is not taken" with Changes freely written from the
  // window: the same for a careful change the window writes, and for a freer one main could not make.
  it('go back and say so when the change is not taken', async () => {
    world.request.mockImplementation(async (method: string) => {
      if (method === 'config.get') {
        return { value: 'smart' }
      }

      throw new Error('no')
    })
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Changes freely' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Asks first/ }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("That didn't save. Try again."))
    expect(screen.getByRole('button', { name: 'Changes freely' })).toBeTruthy()
  })

  it('say so when main could not make a freer level, or the app has no main to ask', async () => {
    world.loosen.mockResolvedValue('failed')
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Changes freely/ }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("That didn't save. Try again."))
    expect(screen.getByRole('button', { name: 'Asks first' })).toBeTruthy()
    cleanup()

    delete (window as unknown as { hermesDesktop?: unknown }).hermesDesktop
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Changes freely/ }))

    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(world.request).not.toHaveBeenCalledWith('config.set', expect.anything())
  })

  it('write nothing when the setting that is already on is chosen', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Asks first/ }))

    expect(world.request).not.toHaveBeenCalledWith('config.set', expect.anything())
    expect(world.call).not.toHaveBeenCalledWith(expect.anything(), expect.objectContaining({ method: 'PUT' }))
  })

  it('set how hard the Agent thinks, and close with Escape without choosing', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Thinks it through' }))
    fireEvent.keyDown(screen.getByRole('menu'), { key: 'Escape' })
    expect(screen.queryByRole('menu')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Thinks it through' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Thinks hard/ }))

    expect(world.think).toHaveBeenCalledWith('high')
  })
})

describe('the dial for how full the conversation is', () => {
  it('is not shown until the engine says how full it is', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    await screen.findByRole('button', { name: 'Asks first' })

    expect(screen.queryByRole('img', { name: /full/ })).toBeNull()
  })

  it('shows the share that is used, as a whole number', async () => {
    usage.set({ context_percent: 34.4 })
    focused.set('c-frank')
    render(<AsksFirst />)

    expect((await screen.findByRole('img', { name: 'This conversation is 34% full' })).textContent).toBe('34% full')
  })

  it('says the conversation will sum itself up when it is nearly full, and never shows more than all of it', async () => {
    usage.set({ context_percent: 140 })
    focused.set('c-frank')
    render(<AsksFirst />)

    expect((await screen.findByRole('img', { name: 'This conversation is 100% full' })).textContent).toMatch(/sum up the older part/)
  })
})

describe('the chip for how the Agent thinks', () => {
  const open = async (name: string) => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name }))
  }

  it('is left out while it is not known how the Agent thinks', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)

    await screen.findByRole('button', { name: 'Asks first' })
    expect(screen.queryByRole('button', { name: /On (your plan|a key)/ })).toBeNull()
  })

  it('says the Agent thinks on a key, with its model, and offers the plan', async () => {
    thinking('key')
    await open('On a key')

    const items = screen.getAllByRole('menuitemradio')

    expect(items.map(item => item.textContent)).toEqual([
      'On your planYour ChatGPT plan. Costs nothing extra. It works in its folder and sends nothing.',
      'On a keyz-ai/glm-5.3-flash. Your Budgets count it.'
    ])
    expect(items[1]?.getAttribute('aria-checked')).toBe('true')
    expect(screen.getByRole('menu').textContent).toContain('A change takes effect with its next Session.')
  })

  // Brief 304, slice 4. Replaces "puts the Agent on the plan and shows it at once" (written from the window): on the plan
  // an Agent is asked nothing inside its folder, so main asks the person first (through plans/api.ts, the one place that
  // sends "plan" to main), and the chip moves once it is changed.
  it('asks main to put the Agent on the plan, and shows it once it is changed', async () => {
    let give: (answer: string) => void = () => {}

    world.setThinks.mockImplementation(() => new Promise(resolve => { give = resolve }))
    thinking('key')
    await open('On a key')
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On your plan/ }))

    expect(world.setThinks).toHaveBeenCalledWith('frank', 'plan')
    expect(screen.getByRole('button', { name: 'On a key' })).toBeTruthy()
    expect(screen.getByRole('status')).toBeTruthy()
    give('changed')

    expect(await screen.findByRole('button', { name: 'On your plan' })).toBeTruthy()
    expect(world.loosen).not.toHaveBeenCalled()
  })

  it('says so when the Agent\'s level was changed somewhere else while the person answered about the plan', async () => {
    world.setThinks.mockRejectedValue(new NotLoosened('moved'))
    thinking('key')
    await open('On a key')
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On your plan/ }))

    await waitFor(() => expect(screen.getByRole('status').textContent).toContain('the level was changed somewhere else'))
    expect(screen.getByRole('button', { name: 'On a key' })).toBeTruthy()
  })

  it('goes back and says so when the change is not taken', async () => {
    thinking('plan')
    world.setThinks.mockRejectedValue(new Error('no'))
    await open('On your plan')
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On a key/ }))

    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'On your plan' })).toBeTruthy()
  })

  it('takes the Owner to the AI accounts page when the plan is not signed in, and changes nothing', async () => {
    thinking('key', false)
    await open('On a key')

    expect(screen.getByRole('menuitemradio', { name: /On your plan/ }).textContent).toContain('Sign in on the AI accounts page first.')
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On your plan/ }))

    expect(world.navigate).toHaveBeenCalledWith('/ai-accounts')
    expect(world.setThinks).not.toHaveBeenCalled()
  })

  it('writes nothing when the way that is already on is chosen', async () => {
    thinking('plan')
    await open('On your plan')
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On your plan/ }))

    expect(world.setThinks).not.toHaveBeenCalled()
  })
})

describe('how much an Agent on the plan may do', () => {
  it('offers two levels, in the words of the plan, and never "asks first"', async () => {
    thinking('plan')
    focused.set('c-frank')
    render(<AsksFirst />)

    fireEvent.click(await screen.findByRole('button', { name: 'Works in its folder' }))

    expect(screen.getAllByRole('menuitemradio').map(item => item.textContent?.split('It ')[0])).toEqual(['Works in its folder', 'Reads only'])
    expect(screen.getByRole('menu').textContent).toContain('you are not asked before a change inside the folder')
  })

  // Brief 304, slice 2: before, choosing it wrote "smart" for the engine, which the Agent kept back on a key.
  it('asks main to take read only back for "Works in its folder", and never writes the engine\'s setting', async () => {
    mainAnswers()
    thinking('plan')
    answers('manual', true)
    focused.set('c-frank')
    render(<AsksFirst />)

    fireEvent.click(await screen.findByRole('button', { name: 'Reads only' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Works in its folder/ }))

    expect(world.loosen).toHaveBeenCalledWith({ kind: 'level', agentId: 'frank', to: 'works' })
    expect(world.request).not.toHaveBeenCalledWith('config.set', expect.anything())
  })

  it('writes nothing for "Works in its folder" when the Agent already works in its folder', async () => {
    thinking('plan')
    focused.set('c-frank')
    render(<AsksFirst />)

    fireEvent.click(await screen.findByRole('button', { name: 'Works in its folder' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Works in its folder/ }))

    expect(world.loosen).not.toHaveBeenCalled()
    expect(world.request).not.toHaveBeenCalledWith('config.set', expect.anything())
  })

  it('sets the Agent to read only through the same door as for any Agent', async () => {
    thinking('plan')
    focused.set('c-frank')
    render(<AsksFirst />)

    fireEvent.click(await screen.findByRole('button', { name: 'Works in its folder' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Reads only/ }))

    expect(await screen.findByRole('button', { name: 'Reads only' })).toBeTruthy()
    await waitFor(() => expect(world.call).toHaveBeenCalledWith('/agents/frank/reads-only', { method: 'PUT', body: { reads_only: true } }))
  })
})

import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'

const rest = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: rest.call }))

import { StoreShelf } from './StoreShelf'

const SHA = 'a'.repeat(64)
const TOKEN = 'a1b2c3d4e5f60718293a4b5c6d7e8f90'

const BAKERY: Workspace = {
  id: 1,
  name: 'Bakery',
  memberIds: ['frank'],
  readerIds: [],
  memoryCount: 0,
  folder: 'C:\\Bakery'
}

const card = (over: Record<string, unknown> = {}) => ({
  id: 'item-0000001',
  maker_id: 'maker-000001',
  kind: 'plugin',
  name: 'Booking calendar',
  line: 'People pick a time; you get a note.',
  reaches: ['Keeps notes in its own box', 'Talks to one service'],
  price: { kind: 'free' },
  checked: true,
  ...over
})

const page = (over: Record<string, unknown> = {}) => ({
  ...card(over),
  maker_name: 'Kagabo Studio',
  sha256: SHA,
  versions: [{ version: 1 }],
  ...over
})

const KIT = card({
  id: 'item-0000002',
  kind: 'starter-kit',
  name: 'Market stall',
  line: 'A shop for fruit.',
  reaches: [],
  price: { kind: 'maker_site', url: 'https://mutoni.example/buy', host: 'mutoni.example' }
})

const sheet = {
  plugin: {
    id: 'booking',
    name: 'Booking calendar',
    description: 'Bookings.',
    version: '1.0.0',
    start: 'index.html',
    kind: 'simple',
    reach: { network: [], account: null, files: [], checkout: null },
    actions: []
  },
  maker: 'Kagabo Studio',
  came_from: 'store',
  commit: SHA,
  files: 2,
  size: 100,
  fingerprint: 'f'.repeat(64),
  update_of: null,
  new: { network: [], account: [], files: [], checkout: [] },
  removed: { network: [], account: [], files: [], checkout: [] },
  changed_actions: [],
  new_actions: [],
  choices: {},
  staged: TOKEN
}

type Answer = unknown | ((body: unknown) => unknown)
let answers: Record<string, Answer> = {}

beforeEach(() => {
  answers = {
    '/online/store/items': { items: [card(), KIT, card({ id: 'item-bad', checked: false })], left_out: 0 },
    '/online/store/items/item-0000001': page(),
    '/online/store/items/item-0000002': {
      ...KIT,
      maker_name: 'Mutoni',
      sha256: SHA,
      versions: [{ version: 1 }, { version: 2 }]
    },
    '/online/store/makers/maker-000001': {
      id: 'maker-000001',
      name: 'Kagabo Studio',
      about: 'Calendars for small shops.',
      items: [card()],
      left_out: 0
    }
  }
  rest.call.mockImplementation(async (path: string, options?: { body?: unknown }) => {
    const answer = answers[path.split('?')[0] === '/online/store/items' ? '/online/store/items' : path]

    if (answer === undefined) {
      throw new Error(`unexpected call ${path}`)
    }

    return typeof answer === 'function' ? (answer as (body: unknown) => unknown)(options?.body) : answer
  })
})
afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

const open = async (name: string) => {
  fireEvent.click(await screen.findByText(name, { selector: 'span' }))
  await screen.findByRole('heading', { name })
}

describe('the store, from other people', () => {
  it('shows only cards it can read, each checked by Joyfillia, with its reach and its price', async () => {
    render(<StoreShelf query="" target={BAKERY} />)

    const list = await screen.findByRole('list', { name: 'From other people' })
    const cards = within(list).getAllByRole('listitem')

    expect(cards).toHaveLength(2)
    expect(within(cards[0]).getByText('Checked by Joyfillia')).toBeTruthy()
    expect(within(cards[0]).getByText('Talks to one service')).toBeTruthy()
    expect(within(cards[1]).getByText("Sold on the maker's site")).toBeTruthy()
    expect(within(cards[1]).getByText('Reaches nothing')).toBeTruthy()
    expect(screen.getByText('One item could not be read and is not shown.')).toBeTruthy()
  })

  it('shows words from the store as text, never as HTML', async () => {
    answers['/online/store/items'] = { items: [card({ name: '<img src=x onerror=alert(1)>' })], left_out: 0 }
    const { container } = render(<StoreShelf query="" target={BAKERY} />)

    expect(await screen.findByText('<img src=x onerror=alert(1)>')).toBeTruthy()
    expect(container.querySelector('img')).toBeNull()
  })

  it("opens an item's page and its maker's page", async () => {
    render(<StoreShelf query="" target={BAKERY} />)
    await open('Booking calendar')

    expect(screen.getByText('What it can reach')).toBeTruthy()
    expect(screen.getByText('Version 1')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: "The maker's page" }))

    expect(await screen.findByRole('heading', { name: 'Kagabo Studio' })).toBeTruthy()
    expect(screen.getByText('Calendars for small shops.')).toBeTruthy()
  })

  it('installs a plugin only through the install sheet, sending the copy it showed', async () => {
    answers['/online/store/look'] = (body: unknown) => {
      expect(body).toEqual({ item_id: 'item-0000001' })

      return { kind: 'plugin', item: page(), look: sheet }
    }

    answers['/plugins/install'] = (body: unknown) => {
      expect(body).toEqual({ staged: TOKEN, seen: 'f'.repeat(64) })

      return { plugin: {} }
    }

    render(<StoreShelf query="" target={BAKERY} />)
    await open('Booking calendar')
    fireEvent.click(screen.getByRole('button', { name: 'Install' }))

    const dialog = await screen.findByRole('dialog')
    expect(rest.call).not.toHaveBeenCalledWith('/plugins/install', expect.anything())
    expect(within(dialog).queryByText(/commit/)).toBeNull()
    fireEvent.click(within(dialog).getByRole('button', { name: 'Install' }))

    expect(await screen.findByText('Booking calendar is installed. It is on the Plugins page.')).toBeTruthy()
    expect(rest.call).toHaveBeenCalledWith('/plugins/install', expect.anything())
  })

  it('adds a Library item to the Workspace only after showing what it adds', async () => {
    answers['/online/store/look'] = {
      kind: 'starter-kit',
      item: { ...KIT, maker_name: 'Mutoni', sha256: SHA, versions: [{ version: 1 }] },
      staged: TOKEN,
      adds: {
        id: 'market-stall',
        kind: 'starter-kit',
        name: 'Market stall',
        line: 'A shop.',
        adds: ['prices.md'],
        skills: [],
        prompts: []
      },
      follows: []
    }

    answers['/online/store/add'] = (body: unknown) => {
      expect(body).toEqual({ staged: TOKEN, workspace_id: 1 })

      return { added: { item_id: 'market-stall', copied: ['prices.md'] }, trust: { changed: [], failed: [] } }
    }

    render(<StoreShelf query="" target={BAKERY} />)
    await open('Market stall')
    fireEvent.click(screen.getByRole('button', { name: 'Install' }))

    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByText('This adds to Bakery:')).toBeTruthy()
    expect(within(dialog).getByText('prices.md')).toBeTruthy()
    expect(rest.call).not.toHaveBeenCalledWith('/online/store/add', expect.anything())
    fireEvent.click(within(dialog).getByRole('button', { name: 'Add to Bakery' }))

    expect(await screen.findByText('Market stall was added to Bakery.')).toBeTruthy()
  })

  it("shows a refusal in the add-on's words, with the key check's findings", async () => {
    answers['/online/store/look'] = () => {
      throw new Error(
        '422: {"detail":{"message":"This package holds what looks like a key or a password, so it was not opened.","findings":[{"path":"app.js","line":3,"sentence":"Looks like a key."}]}}'
      )
    }

    render(<StoreShelf query="" target={BAKERY} />)
    await open('Booking calendar')
    fireEvent.click(screen.getByRole('button', { name: 'Install' }))

    expect(await screen.findByText(/holds what looks like a key/)).toBeTruthy()
    expect(screen.getByText('app.js, line 3: Looks like a key.')).toBeTruthy()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('reports an item with the id and the reason only', async () => {
    answers['/online/store/report'] = (body: unknown) => {
      expect(body).toEqual({ item_id: 'item-0000001', reason: 'It asks for my bank password.' })

      return { done: true }
    }

    render(<StoreShelf query="" target={BAKERY} />)
    await open('Booking calendar')
    fireEvent.click(screen.getByRole('button', { name: 'Report it' }))

    const dialog = await screen.findByRole('dialog')
    const send = within(dialog).getByRole('button', { name: 'Send the report' }) as HTMLButtonElement
    expect(send.disabled).toBe(true)
    fireEvent.change(within(dialog).getByRole('textbox'), { target: { value: 'It asks for my bank password.' } })
    fireEvent.click(send)

    expect(await screen.findByText('Thank you. The report was sent.')).toBeTruthy()
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  it("says the store could not be reached in the add-on's own sentence", async () => {
    answers['/online/store/items'] = () => {
      throw new Error('422: {"detail":"Joyfillia\'s online service did not answer in time."}')
    }

    render(<StoreShelf query="" target={BAKERY} />)

    expect(await screen.findByText("Joyfillia's online service did not answer in time.")).toBeTruthy()
  })
})

describe('send back 1 (review 133)', () => {
  it('says every card and page comes from the store, in Joyfillia’s words', async () => {
    render(<StoreShelf query="" target={BAKERY} />)

    const list = await screen.findByRole('list', { name: 'From other people' })

    for (const one of within(list).getAllByRole('listitem')) {
      expect(within(one).getByText(/From the store/)).toBeTruthy()
    }

    await open('Booking calendar')
    expect(screen.getByRole('button', { name: 'From the store, by Kagabo Studio' })).toBeTruthy()
  })

  it('shows a guided Session’s whole instruction and every skill’s whole text before the press', async () => {
    const instruction = 'Ask one question at a time. Then write the plan in the Workspace.'
    const skill = '---\nname: calm\n---\nUse the calm colours. Never send anything.\n'

    answers['/online/store/look'] = {
      kind: 'starter-kit',
      item: { ...KIT, maker_name: 'Mutoni', sha256: SHA, versions: [{ version: 1 }] },
      staged: TOKEN,
      adds: {
        id: 'market-stall',
        kind: 'starter-kit',
        name: 'Market stall',
        line: 'A shop.',
        adds: ['prices.md'],
        skills: [],
        prompts: [],
        steps: ['One.'],
        instruction
      },
      follows: [{ path: '.agents/skills/calm/SKILL.md', text: skill }]
    }
    render(<StoreShelf query="" target={BAKERY} />)
    await open('Market stall')
    fireEvent.click(screen.getByRole('button', { name: 'Install' }))

    const dialog = await screen.findByRole('dialog')

    expect(within(dialog).getByText('The maker’s words, which an Agent will follow')).toBeTruthy()
    expect(within(dialog).getByText(instruction)).toBeTruthy()
    expect(within(dialog).getByText('.agents/skills/calm/SKILL.md')).toBeTruthy()
    expect(within(dialog).getByText((_, node) => node?.tagName === 'PRE' && node.textContent === skill)).toBeTruthy()
  })

  it('refuses a Library look that does not say what an Agent will follow', async () => {
    answers['/online/store/look'] = {
      kind: 'starter-kit',
      item: { ...KIT, maker_name: 'Mutoni', sha256: SHA, versions: [{ version: 1 }] },
      staged: TOKEN,
      adds: {
        id: 'market-stall',
        kind: 'starter-kit',
        name: 'Market stall',
        line: 'A shop.',
        adds: [],
        skills: [],
        prompts: []
      }
    }
    render(<StoreShelf query="" target={BAKERY} />)
    await open('Market stall')
    fireEvent.click(screen.getByRole('button', { name: 'Install' }))

    expect(await screen.findByText('The store could not be reached. Try again in a moment.')).toBeTruthy()
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})

describe('the questions before a store item is added (brief 400)', () => {
  const PACK = {
    kind: 'design-pack',
    item: { ...KIT, kind: 'design-pack', maker_name: 'Mutoni', sha256: SHA, versions: [{ version: 1 }] },
    staged: TOKEN,
    adds: {
      id: 'calm-paper',
      kind: 'design-pack',
      name: 'Calm paper',
      line: 'Calm.',
      adds: ['.agents/skills/calm/SKILL.md'],
      skills: [],
      prompts: []
    },
    follows: [{ path: '.agents/skills/calm/SKILL.md', text: 'Be calm.' }]
  }

  const asks = (detail: Record<string, unknown>) => {
    throw new Error(`409: ${JSON.stringify(detail)}`)
  }

  const looking = async (answersInTurn: (() => unknown)[]) => {
    const sent: unknown[] = []
    answers['/online/store/look'] = PACK

    answers['/online/store/add'] = (body: unknown) => {
      sent.push(body)

      return answersInTurn[sent.length - 1]()
    }

    render(<StoreShelf query="" target={BAKERY} />)
    await open('Market stall')
    fireEvent.click(screen.getByRole('button', { name: 'Install' }))
    fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Add to Bakery' }))

    return sent
  }

  const BODY = { staged: TOKEN, workspace_id: 1 }
  const done = () => ({ added: { item_id: 'calm-paper', history: true }, trust: { changed: [], failed: [] } })

  it('says what is saved before the folder is given a history, and adds on the one yes', async () => {
    const sent = await looking([() => asks({ detail: 'No history.', seen: null, asks: 'history' }), done])
    const question = await screen.findByRole('group', { name: 'This folder has no history yet.' })

    expect(within(question).getByText(/Adding Market stall keeps one from now on, and first saves the files in it/)).toBeTruthy()
    expect(question.contains(document.activeElement)).toBe(true)
    expect(sent).toEqual([BODY])
    fireEvent.click(within(question).getByRole('button', { name: 'Keep a history and add it' }))

    expect(await screen.findByText('Market stall was added to Bakery.')).toBeTruthy()
    expect(screen.getByText(/keeps this folder’s history from now on/)).toBeTruthy()
    expect(sent).toEqual([BODY, { ...BODY, first_save: true }])
  })

  it('adds nothing on Escape', async () => {
    const sent = await looking([() => asks({ detail: 'No history.', seen: null, asks: 'history' })])
    await screen.findByRole('group', { name: 'This folder has no history yet.' })
    fireEvent.keyDown(document.activeElement as Element, { key: 'Escape' })

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(sent).toHaveLength(1)
  })

  it('brings back what the question showed of a changed design pack, so it is not asked for ever', async () => {
    const sent = await looking([() => asks({ detail: 'Its skill was changed, and the changes go too.', seen: 'abc' }), done])
    expect(await screen.findByText('Its skill was changed, and the changes go too.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Add to Bakery' }))

    expect(await screen.findByText('Market stall was added to Bakery.')).toBeTruthy()
    expect(sent[1]).toEqual({ ...BODY, replace: true, seen: 'abc' })
  })
})

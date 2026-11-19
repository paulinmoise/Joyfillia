import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hermes = vi.hoisted(() => ({
  agentCanAnswer: vi.fn(),
  connectStarterModel: vi.fn(),
  goTo: vi.fn(),
  sendToChiefOfStaff: vi.fn(),
  stillOn: vi.fn(() => true),
  tellAgentWhoItIs: vi.fn(),
  useAgents: vi.fn()
}))

const staff = vi.hoisted(() => ({ company: vi.fn(), setCompany: vi.fn(), setSetupDone: vi.fn() }))
const setup = vi.hoisted(() => ({ useSetupDone: vi.fn((): boolean | null => false), noteSetupDone: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../staff/api', () => ({ staffApi: staff }))
vi.mock('./useSetup', () => setup)
vi.mock('../brain/api', () => ({
  refusal: (error: unknown) => (error instanceof Error && error.message.startsWith('refused: ') ? error.message.slice(9) : null)
}))
vi.mock('../ui/mascots/Mascot', () => ({
  Mascot: ({ name }: { name: string }) => <span data-mascot={name} />
}))

import { Welcome } from './Welcome'

const NAMES = { name: 'Kigali Bakes', owner: 'Moses', ownerEmail: '' }
const NO_NAMES = { name: '', owner: '', ownerEmail: '' }

const field = (name: string) => screen.getByRole('textbox', { name }) as HTMLInputElement
const heading = () => screen.getByRole('heading', { level: 1 }).textContent

/** The order things were asked of the engine in. */
const order: string[] = []

beforeEach(() => {
  vi.clearAllMocks()
  order.length = 0
  setup.useSetupDone.mockReturnValue(false)
  hermes.useAgents.mockReturnValue({
    agents: [{ id: 'default', name: 'Stella', role: 'Chief of Staff', mascot: 'stella' }],
    reach: 'ready'
  })
  hermes.agentCanAnswer.mockResolvedValue(false)
  hermes.stillOn.mockReturnValue(true)
  hermes.tellAgentWhoItIs.mockImplementation(async () => (order.push('tell'), 'told'))
  hermes.sendToChiefOfStaff.mockImplementation(async () => void order.push('hello'))
  staff.company.mockResolvedValue(NO_NAMES)
  staff.setCompany.mockImplementation(async (change: typeof NAMES) => change)
  staff.setSetupDone.mockImplementation(async (done: boolean) => (order.push('done'), done))
})

afterEach(cleanup)

describe('the first run', () => {
  it('says it is getting ready until the engine has answered', () => {
    setup.useSetupDone.mockReturnValue(null)
    render(<Welcome />)

    expect(screen.getByRole('status').textContent).toBe('Getting things ready…')
    expect(screen.queryByRole('textbox')).toBeNull()
  })

  it('starts by asking who the Owner is and what the Company is called', async () => {
    render(<Welcome />)

    await waitFor(() => expect(heading()).toBe('Welcome to Joyfillia'))
    expect(field('Your name').value).toBe('')
    expect(field("Your Company's name").value).toBe('')
    expect(field('Where your Agents email you (optional)').value).toBe('')
    expect(screen.getByText('Step 1 of 3')).toBeTruthy()
  })

  it('never says Hermes', async () => {
    hermes.agentCanAnswer.mockResolvedValue(true)
    staff.company.mockResolvedValueOnce(NO_NAMES)
    const { container } = render(<Welcome />)

    await waitFor(() => expect(heading()).toBe('Welcome to Joyfillia'))
    expect(container.textContent).not.toMatch(/hermes/i)

    fireEvent.change(field('Your name'), { target: { value: 'Moses' } })
    fireEvent.change(field("Your Company's name"), { target: { value: 'Kigali Bakes' } })
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))
    await waitFor(() => expect(heading()).toBe('Meet Stella'))
    expect(container.textContent).not.toMatch(/hermes/i)
  })

  it('keeps the names and moves on to connecting a model', async () => {
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Welcome to Joyfillia'))

    fireEvent.change(field('Your name'), { target: { value: ' Moses ' } })
    fireEvent.change(field("Your Company's name"), { target: { value: 'Kigali Bakes' } })
    fireEvent.change(field('Where your Agents email you (optional)'), { target: { value: 'moses@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))

    await waitFor(() => expect(heading()).toBe('Connect a model'))
    expect(staff.setCompany).toHaveBeenCalledWith({ name: 'Kigali Bakes', owner: 'Moses', ownerEmail: 'moses@example.com' })
    expect(screen.getByText('Step 2 of 3')).toBeTruthy()
  })

  it('asks for a name that is missing and keeps nothing', async () => {
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Welcome to Joyfillia'))

    fireEvent.change(field('Your name'), { target: { value: 'Moses' } })
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))

    expect(screen.getByRole('alert').textContent).toBe("Type your name and your Company's name to go on.")
    expect(staff.setCompany).not.toHaveBeenCalled()
  })

  it("shows the engine's own words when it refuses a name, and stays on the step", async () => {
    staff.setCompany.mockRejectedValue(new Error('refused: That does not look like an email address.'))
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Welcome to Joyfillia'))

    fireEvent.change(field('Your name'), { target: { value: 'Moses' } })
    fireEvent.change(field("Your Company's name"), { target: { value: 'Kigali Bakes' } })
    fireEvent.change(field('Where your Agents email you (optional)'), { target: { value: 'moses' } })
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('That does not look like an email address.'))
    expect(heading()).toBe('Welcome to Joyfillia')
  })

  it('a first run closed at the model step opens again at the model step', async () => {
    staff.company.mockResolvedValue(NAMES)
    render(<Welcome />)

    await waitFor(() => expect(heading()).toBe('Connect a model'))
    expect(screen.queryByRole('textbox')).toBeNull()
  })

  it('connects a model with one OpenRouter key and moves on', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.connectStarterModel.mockResolvedValue(true)
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Connect a model'))

    const key = screen.getByLabelText('Your OpenRouter key') as HTMLInputElement

    // Never shown in the clear, and never offered back by the browser.
    expect(key.type).toBe('password')
    expect(key.autocomplete).toBe('off')

    fireEvent.change(key, { target: { value: 'sk-or-v1-abc' } })
    fireEvent.click(screen.getByRole('button', { name: 'Connect' }))

    await waitFor(() => expect(heading()).toBe('Meet Stella'))
    expect(hermes.connectStarterModel).toHaveBeenCalledWith('sk-or-v1-abc')
  })

  it('says where to get a key', async () => {
    staff.company.mockResolvedValue(NAMES)
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Connect a model'))

    const link = screen.getByRole('link', { name: 'Get an OpenRouter key' }) as HTMLAnchorElement

    expect(link.href).toBe('https://openrouter.ai/keys')
    expect(link.target).toBe('_blank')
  })

  it('says so when the key is saved but the model does not answer, and stays on the step', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.connectStarterModel.mockResolvedValue(false)
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Connect a model'))

    fireEvent.change(screen.getByLabelText('Your OpenRouter key'), { target: { value: 'sk-or-v1-abc' } })
    fireEvent.click(screen.getByRole('button', { name: 'Connect' }))

    await waitFor(() =>
      expect(screen.getByRole('alert').textContent).toBe('The key is saved, but the model does not answer with it. Check the key and try again.')
    )
    expect(heading()).toBe('Connect a model')
  })

  it('says so when the key could not be saved', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.connectStarterModel.mockRejectedValue(new Error('the engine did not save the key'))
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Connect a model'))

    fireEvent.change(screen.getByLabelText('Your OpenRouter key'), { target: { value: 'sk-or-v1-abc' } })
    fireEvent.click(screen.getByRole('button', { name: 'Connect' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("That key couldn't be saved. Try again."))
    expect((screen.getByRole('button', { name: 'Connect' }) as HTMLButtonElement).disabled).toBe(false)
  })

  it('says so in plain words when the provider does not know the key, or could not be asked', async () => {
    const notTaken = (why: string) => Object.assign(new Error('not taken'), { name: 'KeyNotTaken', why })

    staff.company.mockResolvedValue(NAMES)
    hermes.connectStarterModel.mockRejectedValueOnce(notTaken('refused')).mockRejectedValueOnce(notTaken('unchecked'))
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Connect a model'))

    fireEvent.change(screen.getByLabelText('Your OpenRouter key'), { target: { value: 'sk-or-v1-wrong' } })
    fireEvent.click(screen.getByRole('button', { name: 'Connect' }))
    await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/OpenRouter does not know this key/))
    expect(heading()).toBe('Connect a model')

    fireEvent.click(screen.getByRole('button', { name: 'Connect' }))
    await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/could not be checked with OpenRouter/))
  })

  it('asks nothing of the engine while the key field is empty', async () => {
    staff.company.mockResolvedValue(NAMES)
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Connect a model'))

    fireEvent.click(screen.getByRole('button', { name: 'Connect' }))

    expect(hermes.connectStarterModel).not.toHaveBeenCalled()
  })

  it("opens the engine's own page for model keys for an Owner with another provider", async () => {
    staff.company.mockResolvedValue(NAMES)
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Connect a model'))

    fireEvent.click(screen.getByRole('button', { name: 'Use another provider' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/settings?tab=providers&pview=keys')
  })

  it('the model step cannot be passed until an Agent can answer', async () => {
    staff.company.mockResolvedValue(NAMES)
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Connect a model'))

    expect(hermes.agentCanAnswer).toHaveBeenCalledWith('default')
    expect(screen.queryByRole('button', { name: /Say hello/ })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Continue' })).toBeNull()

    // Still nothing connected: checking again changes nothing.
    fireEvent.click(screen.getByRole('button', { name: 'Check again' }))
    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('No model is connected yet.'))
    expect(heading()).toBe('Connect a model')

    hermes.agentCanAnswer.mockResolvedValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Check again' }))

    await waitFor(() => expect(heading()).toBe('Meet Stella'))
  })

  it('does not take a check that failed for a model that is connected', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockRejectedValue(new Error('the engine did not answer'))
    render(<Welcome />)

    await waitFor(() => expect(heading()).toBe('Connect a model'))
  })

  it('goes straight to meeting the Chief of Staff when a model is already connected', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)

    const { container } = render(<Welcome />)

    await waitFor(() => expect(heading()).toBe('Meet Stella'))
    expect(screen.getByText('Step 3 of 3')).toBeTruthy()
    expect(container.querySelector('[data-mascot="stella"]')).toBeTruthy()
  })

  it('calls the Chief of Staff by the name and character the Owner gave it', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)
    hermes.useAgents.mockReturnValue({ agents: [{ id: 'default', name: 'Imena', role: 'Chief of Staff', mascot: 'teta' }], reach: 'ready' })

    const { container } = render(<Welcome />)

    await waitFor(() => expect(heading()).toBe('Meet Imena'))
    expect(screen.getByRole('button', { name: 'Say hello to Imena' })).toBeTruthy()
    expect(container.querySelector('[data-mascot="teta"]')).toBeTruthy()
  })

  it('tells the Chief of Staff who it is, then marks the first run done, then says hello', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Meet Stella'))

    fireEvent.click(screen.getByRole('button', { name: 'Say hello to Stella' }))

    await waitFor(() => expect(order).toEqual(['tell', 'done', 'hello']))
    expect(hermes.tellAgentWhoItIs).toHaveBeenCalledWith('default')
    expect(staff.setSetupDone).toHaveBeenCalledWith(true)
    expect(setup.noteSetupDone).toHaveBeenCalledWith(true)
    expect(hermes.sendToChiefOfStaff.mock.calls[0][0]).toMatch(/^We are just getting started\./)
    // The conversation opens by itself; the Owner is not sent anywhere else.
    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it('goes on when the text the Chief of Staff has is the one the Owner wrote', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)
    hermes.tellAgentWhoItIs.mockImplementation(async () => (order.push('tell'), 'owners-own'))
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Meet Stella'))

    fireEvent.click(screen.getByRole('button', { name: 'Say hello to Stella' }))

    await waitFor(() => expect(order).toEqual(['tell', 'done', 'hello']))
  })

  it('is not done, and says nothing to it, when the Chief of Staff could not be told who it is', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)
    hermes.tellAgentWhoItIs.mockResolvedValue('failed')
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Meet Stella'))

    fireEvent.click(screen.getByRole('button', { name: 'Say hello to Stella' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("Stella couldn't be set up just now. Try again."))
    expect(staff.setSetupDone).not.toHaveBeenCalled()
    expect(hermes.sendToChiefOfStaff).not.toHaveBeenCalled()
    expect((screen.getByRole('button', { name: 'Say hello to Stella' }) as HTMLButtonElement).disabled).toBe(false)
  })

  it('says nothing to it when the first run could not be marked done', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)
    staff.setSetupDone.mockRejectedValue(new Error('the engine did not answer'))
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Meet Stella'))

    fireEvent.click(screen.getByRole('button', { name: 'Say hello to Stella' }))

    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(setup.noteSetupDone).not.toHaveBeenCalled()
    expect(hermes.sendToChiefOfStaff).not.toHaveBeenCalled()
  })

  it('cannot be asked twice while it is working', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)
    hermes.tellAgentWhoItIs.mockReturnValue(new Promise(() => {}))
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Meet Stella'))

    fireEvent.click(screen.getByRole('button', { name: 'Say hello to Stella' }))
    fireEvent.click(screen.getByRole('button', { name: 'One moment…' }))

    expect(hermes.tellAgentWhoItIs).toHaveBeenCalledTimes(1)
  })

  it('opens Mission Control when the hello did not go out and the welcome is still on screen', async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)
    hermes.sendToChiefOfStaff.mockRejectedValue(new Error('the conversation did not open'))
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Meet Stella'))

    fireEvent.click(screen.getByRole('button', { name: 'Say hello to Stella' }))

    await waitFor(() => expect(hermes.goTo).toHaveBeenCalledWith('/mission-control'))
    expect(hermes.stillOn).toHaveBeenCalledWith('/welcome')
  })

  it("leaves the Owner in the conversation when the hello is waiting in its message box", async () => {
    staff.company.mockResolvedValue(NAMES)
    hermes.agentCanAnswer.mockResolvedValue(true)
    hermes.stillOn.mockReturnValue(false)
    hermes.sendToChiefOfStaff.mockRejectedValue(new Error('the message box did not take the message in time'))
    render(<Welcome />)
    await waitFor(() => expect(heading()).toBe('Meet Stella'))

    fireEvent.click(screen.getByRole('button', { name: 'Say hello to Stella' }))

    await waitFor(() => expect(hermes.stillOn).toHaveBeenCalled())
    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it('an Owner who already has a Company is sent to Mission Control and shown nothing', async () => {
    setup.useSetupDone.mockReturnValue(true)
    const { container } = render(<Welcome />)

    await waitFor(() => expect(hermes.goTo).toHaveBeenCalledWith('/mission-control'))
    expect(container.textContent).toBe('')
    expect(staff.company).not.toHaveBeenCalled()
  })

  it("says so when the Company's names cannot be read, and offers to try again", async () => {
    staff.company.mockRejectedValueOnce(new Error('the engine did not answer'))
    render(<Welcome />)

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("Joyfillia can't reach its engine right now."))

    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    await waitFor(() => expect(heading()).toBe('Welcome to Joyfillia'))
  })
})

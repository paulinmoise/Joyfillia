// JOYBOT: brief 275, slice 2. The chat's slash menu offers only commands whose road main's relay passes
// (plugins/joybot/slashOffer.ts).
import { beforeEach, describe, expect, it } from 'vitest'

import { CanonicalDesktopProtocol } from '@/api/canonical-protocol'
import { offersSlashCommand } from '@/plugins/joybot/slashOffer'

import { socketDoorPass } from '../../electron/socket-door'

import {
  filterDesktopCommandsCatalog,
  isDesktopSlashCommand,
  isDesktopSlashSuggestion,
  isDesktopSlashSuggestionWithOptions,
  rememberDesktopCommandsCatalog,
  resolveDesktopCommand
} from './desktop-slash-commands'

const OFFERED = [
  '/new', '/help', '/steer', '/queue', '/history', '/config', '/retry', '/undo', '/compress', '/title', '/branch', '/reasoning',
  '/timestamps', '/palette', '/skin', '/export', '/import', '/profile', '/agents'
]

const REFUSED_ON_THE_ROAD = [
  // The engine's own commands (slash.exec), first those that answer a card or switch asking off.
  '/approve', '/deny', '/approvals', '/yolo', '/memory', '/tools', '/skills', '/goal', '/plan', '/usage',
  // The app's own handlers that send a method main refuses.
  '/stop', '/btw', '/background', '/rollback', '/save', '/wake', '/handoff', '/browser', '/pet', '/hatch',
  '/journey', '/status',
  // A skill or a quick command by slash.
  '/my-skill', '/ship-it'
]

describe('the slash menu in Joyfillia', () => {
  beforeEach(() => rememberDesktopCommandsCatalog(undefined))

  it.each(OFFERED)('offers %s', command => {
    expect(isDesktopSlashSuggestion(command)).toBe(true)
  })

  it.each(REFUSED_ON_THE_ROAD)('does not offer %s', command => {
    expect(isDesktopSlashSuggestion(command)).toBe(false)
  })

  it('opens the model and conversation pickers, which the menu leaves to their own buttons', () => {
    expect(offersSlashCommand(resolveDesktopCommand('/model')?.surface)).toBe(true)
    expect(offersSlashCommand(resolveDesktopCommand('/resume')?.surface)).toBe(true)
  })

  it('shows an alias typed in full only when its command is offered', () => {
    expect(isDesktopSlashSuggestionWithOptions('/reset', { exactAlias: '/reset' })).toBe(true)
    expect(isDesktopSlashSuggestionWithOptions('/s', { exactAlias: '/s' })).toBe(true)
    expect(isDesktopSlashSuggestionWithOptions('/tasks', { exactAlias: '/tasks' })).toBe(true)
    expect(isDesktopSlashSuggestionWithOptions('/bg', { exactAlias: '/bg' })).toBe(false)
  })

  it('lists in /help and the menu only what is offered, skills included', () => {
    const filtered = filterDesktopCommandsCatalog({
      categories: [{ name: 'Session', pairs: [['/new', 'Start a new session'], ['/stop', 'Stop'], ['/approve', 'Approve']] }],
      pairs: [['/new', 'Start a new session'], ['/stop', 'Stop'], ['/ship-it', 'Run release checklist']],
      skill_count: 1
    })

    expect(filtered.categories?.flatMap(section => section.pairs.map(([command]) => command))).toEqual(['/new'])
    expect(filtered.pairs?.map(([command]) => command)).toEqual(['/new'])
    expect(filtered.skill_count).toBe(0)
  })

  it('still runs a command typed by hand, so its refusal is shown and not swallowed', () => {
    expect(isDesktopSlashCommand('/stop')).toBe(true)
    expect(isDesktopSlashCommand('/my-skill')).toBe(true)
  })
})

// What each offered command's handler asks of the engine (app/session/hooks/use-prompt-actions: slash.ts,
// slash-session-commands.ts, slash-desktop-commands.ts), written as the window writes it on the wire
// (api/canonical-protocol.ts: prepare and wire), and judged by main's list (electron/socket-door.ts).
const SENDS: Record<string, [string, Record<string, unknown>][]> = {
  '/help': [['commands.catalog', { session_id: 's' }]],
  '/steer': [['session.steer', { session_id: 's', text: 'shorter please' }]],
  '/queue': [['prompt.submit', { session_id: 's', text: 'and then this', submission_id: 'q1' }]],
  '/history': [['session.resume', { session_id: 's' }]],
  '/config': [['config.get', { session_id: 's', key: 'full' }]],
  '/retry': [['session.rewind', { session_id: 's', target_message_id: 7, derived_target: true }], ['prompt.submit', { session_id: 's', text: 'again', submission_id: 'r1' }]],
  '/undo': [
    ['session.rewind', { session_id: 's', target_message_id: 7, derived_target: true }],
    ['rollback.list', { session_id: 's', undo_since: 1764467700.5, undo_message_id: 7 }]
  ],
  '/agents': [['subagent.list', { session_id: 's' }], ['process.list', { session_id: 's' }]],
  '/compress': [['session.compress', { session_id: 's' }], ['session.compress', { session_id: 's', focus_topic: 'the budget' }]],
  '/title': [['session.title', { session_id: 's', title: 'Quotes for May' }]],
  '/branch': [['session.branch', { session_id: 's', through_message_id: 7 }]],
  '/reasoning': [['config.get', { key: 'reasoning', session_id: 's' }], ['config.set', { key: 'reasoning', value: 'high', session_id: 's' }]]
}

// And what a command left out asks first, refused there.
const REFUSED_SENDS: Record<string, [string, Record<string, unknown>]> = {
  '/stop': ['process.stop', { session_id: 's' }],
  '/btw': ['prompt.btw', { session_id: 's', text: 'x' }],
  '/background': ['prompt.background', { session_id: 's', text: 'x' }],
  '/save': ['session.save', { session_id: 's' }],
  '/rollback': ['rollback.list', { session_id: 's' }],
  '/wake': ['wake.start', { persist: true }],
  '/browser': ['browser.manage', { action: 'status' }],
  '/status': ['session.status', { session_id: 's' }],
  '/yolo': ['config.set', { key: 'yolo', value: true, session_id: 's' }],
  '/approve': ['slash.exec', { session_id: 's', command: '/approve' }],
  '/my-skill': ['slash.exec', { session_id: 's', command: '/my-skill go' }]
}

function onTheWire(method: string, params: Record<string, unknown>): string {
  const protocol = new CanonicalDesktopProtocol()
  protocol.result('session.resume', { session_id: 's' }, { session_id: 's', revision: 3, execution_generation: 2 })
  const prepared = protocol.prepare(method, params)

  return JSON.stringify({ jsonrpc: '2.0', id: 1, method: protocol.wire(method, prepared), params: prepared })
}

describe('what an offered command sends passes main\'s list', () => {
  it.each(Object.entries(SENDS))('%s', (command, sends) => {
    expect(isDesktopSlashSuggestion(command)).toBe(true)

    for (const [method, params] of sends) {
      const frame = onTheWire(method, params)
      expect(socketDoorPass(frame).answer, frame).toMatchObject({ listed: true })
    }
  })

  it.each(Object.entries(REFUSED_SENDS))('%s is not offered: what it sends first is refused', (command, [method, params]) => {
    expect(isDesktopSlashSuggestion(command)).toBe(false)
    const frame = onTheWire(method, params)
    expect(socketDoorPass(frame).answer.listed, frame).toBe(false)
  })
})

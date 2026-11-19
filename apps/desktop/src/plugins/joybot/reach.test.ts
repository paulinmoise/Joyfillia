import { describe, expect, it } from 'vitest'

import { resolveReach } from './reach'

const base = { socket: 'open', reachedBefore: false, rosterError: false, rosterPending: false, liveError: false }

describe('resolveReach', () => {
  it('is ready when the socket is open and both lists loaded', () => {
    expect(resolveReach(base)).toBe('ready')
  })

  it('is connecting on the first start, before the engine has ever answered', () => {
    expect(resolveReach({ ...base, socket: 'idle' })).toBe('connecting')
    expect(resolveReach({ ...base, socket: 'connecting' })).toBe('connecting')
    expect(resolveReach({ ...base, rosterPending: true })).toBe('connecting')
  })

  it('is lost, not "starting", when it reconnects after having been reached', () => {
    expect(resolveReach({ ...base, socket: 'connecting', reachedBefore: true })).toBe('lost')
    expect(resolveReach({ ...base, socket: 'idle', reachedBefore: true })).toBe('lost')
  })

  it('is lost when the socket closed or errored', () => {
    expect(resolveReach({ ...base, socket: 'closed' })).toBe('lost')
    expect(resolveReach({ ...base, socket: 'error' })).toBe('lost')
  })

  it('is lost when the list of Agents cannot be read', () => {
    expect(resolveReach({ ...base, rosterError: true })).toBe('lost')
  })

  it('is lost when who is working or waiting cannot be read, so nothing is claimed about it', () => {
    expect(resolveReach({ ...base, liveError: true })).toBe('lost')
  })
})

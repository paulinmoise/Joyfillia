// The account's calls, through the add-on's doors under `/online/account` (phase 9). The screens never
// call the online service and never see the account's token: the add-on keeps it in the Vault.
import { call, refusal } from '../brain/api'

/** What Your account shows, as the add-on answers it. */
export interface AccountStatus {
  /** The online service can be called. */
  on: boolean
  /** The app was handed the test service on this computer: the page says so. */
  testService: boolean
  /** Why the service is off, or why the account could not be checked just now; else null. */
  sentence: null | string
  signedIn: boolean
  email: null | string
}

export interface CodeSent {
  requestId: string
  email: string
}

interface WireStatus {
  on?: unknown
  test_service?: unknown
  sentence?: unknown
  signed_in?: unknown
  email?: unknown
}

/** Reads the add-on's answer; anything not of its shape counts as signed out with the service off. */
export function toStatus(wire: WireStatus): AccountStatus {
  const signedIn = wire.signed_in === true

  return {
    on: wire.on === true,
    testService: wire.test_service === true,
    sentence: typeof wire.sentence === 'string' && wire.sentence ? wire.sentence : null,
    signedIn,
    email: signedIn && typeof wire.email === 'string' && wire.email ? wire.email : null
  }
}

function toCodeSent(wire: { request_id?: unknown; email?: unknown }): CodeSent {
  if (typeof wire.request_id !== 'string' || typeof wire.email !== 'string') {
    throw new Error('the add-on answered without a request id')
  }

  return { requestId: wire.request_id, email: wire.email }
}

export const accountApi = {
  async status(): Promise<AccountStatus> {
    return toStatus(await call<WireStatus>('/online/account'))
  },

  async askCode(email: string): Promise<CodeSent> {
    return toCodeSent(await call('/online/account/code', { method: 'POST', body: { email } }))
  },

  async signIn(requestId: string, code: string): Promise<{ email: string }> {
    const wire = await call<{ email?: unknown }>('/online/account/sign-in', { method: 'POST', body: { request_id: requestId, code } })

    return { email: typeof wire.email === 'string' ? wire.email : '' }
  },

  /** `toldService` is false when the sign-in was removed here but the service could not be told. */
  async signOut(everywhere: boolean): Promise<{ toldService: boolean }> {
    const wire = await call<{ told_service?: unknown }>('/online/account/sign-out', { method: 'POST', body: everywhere ? { everywhere: true } : {} })

    return { toldService: wire.told_service === true }
  },

  async askDeleteCode(): Promise<CodeSent> {
    return toCodeSent(await call('/online/account/delete-code', { method: 'POST' }))
  },

  async deleteAccount(requestId: string, code: string): Promise<void> {
    await call('/online/account/delete', { method: 'POST', body: { request_id: requestId, code } })
  }
}

/** The add-on's own sentence for a refusal, else the page's general one. */
export function saidWhy(error: unknown, otherwise: string): string {
  return refusal(error) ?? otherwise
}

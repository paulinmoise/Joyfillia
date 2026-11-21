// What the screens say about money and requests, worked out from the data. Pure functions only.
import { t } from '../i18n'

import { type ApprovalRequest, isHistoryAsk, isHistoryHold, type RequestKind, type Spend } from './api'

const text = t.approvals

const MONEY = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2, maximumFractionDigits: 2 })

/** "$0.42". Spending too small to show in cents is "under $0.01", never "$0.00": something was spent. */
export function dollars(amount: number): string {
  return amount > 0 && amount < 0.005 ? `under ${MONEY.format(0.01)}` : MONEY.format(amount)
}

/** What was spent, for a line that may also hold calls with no known price: "$0.42",
 *  "$0.42 + 2 not priced", "3 calls not priced". An unknown amount is never shown as "$0.00". */
export function spentLabel(spent: number, unpriced: number, onPlan = 0): string {
  const money = t.settings.budgets
  const parts: string[] = spent > 0 ? [dollars(spent)] : []

  // A call on a plan has no amount of its own: "$0.00" beside it would read as "it was free".
  if (onPlan > 0) {
    parts.push(parts.length ? money.onPlanShort(onPlan) : money.onPlan(onPlan))
  }

  if (unpriced > 0) {
    parts.push(parts.length ? money.notPricedShort(unpriced) : money.notPriced(unpriced))
  }

  return parts.length ? parts.join(' + ') : dollars(spent)
}

/** The warning that calls without a price slip past every Budget. Null when every call has one. */
export function unpricedReason(spend: Spend): null | string {
  return spend.unpricedCalls > 0 ? t.settings.budgets.reached.unpriced(spend.unpricedCalls) : null
}

/** "just now", "4 min ago", "2 h ago". */
export function agoLabel(at: string, now: number): string {
  const minutes = Math.floor((now - new Date(at).getTime()) / 60_000)

  if (!Number.isFinite(minutes) || minutes < 1) {
    return text.ago.now
  }

  return minutes < 60 ? text.ago.minutes(minutes) : text.ago.hours(Math.floor(minutes / 60))
}

export function kindLabel(kind: RequestKind): string {
  return text.kinds[kind] ?? text.kinds.tool
}

type Card = Pick<ApprovalRequest, 'hold' | 'kind' | 'summary' | 'wall'>

/** The tag on a card: both cards about a folder's hidden history are tagged by it, not as outside the folder.
 *  A card of the wall around a team's worker has its own. */
export function tagLabel(request: Card): string {
  if (request.wall) {
    return text.kinds.outsideCopy
  }

  return isHistoryHold(request) || isHistoryAsk(request) ? text.kinds.history : kindLabel(request.kind)
}

/** The head of a card about a folder's hidden history, or of the wall around a team's worker; null for any
 *  other card. A held card is no Agent's request. */
export function historyHead(request: Card, agent: string): null | string {
  if (request.wall) {
    return text.detail.changedOutside(agent)
  }

  if (isHistoryHold(request)) {
    return text.detail.appeared
  }

  return isHistoryAsk(request) ? text.detail.asksHistory(agent) : null
}

/** What became of a request: "You approved it 2 min ago", "Lost when the engine restarted. Ask again". */
export function outcomeLabel(request: ApprovalRequest, now: number): string {
  const ago = agoLabel(request.decidedAt ?? request.askedAt, now)

  switch (request.outcome) {
    case 'approved':
      return text.outcome.approved(ago)

    case 'declined':
      return text.outcome.declined(ago)

    case 'timed_out':
      return text.outcome.timed_out

    case 'cancelled':
      return text.outcome.cancelled

    case 'lost':
      return text.outcome.lost

    case 'unattended':
      return text.outcome.unattended

    case 'in_task':
      return text.outcome.in_task

    case 'unasked':
      return text.outcome.unasked

    case 'approvals_off':
      return text.outcome.approvals_off

    default:
      return text.outcome.waiting
  }
}

/** What the Owner typed into a Budget box. An empty box is no limit (null). Anything that is not
 *  a number goes to the engine as typed, so the refusal the Owner reads is the engine's own. */
export function parseBudget(typed: string): null | number | string {
  const cleaned = typed.trim().replace(/^\$/, '').replace(/,/g, '').trim()

  if (!cleaned) {
    return null
  }

  const amount = Number(cleaned)

  return Number.isFinite(amount) ? amount : typed.trim()
}

/** How much of a Budget is used, from 0 to 1. Null when there is no limit to measure against. */
export function share(spent: number, budget: null | number): null | number {
  return budget === null || budget <= 0 ? null : Math.min(1, Math.max(0, spent / budget))
}

/** One line per reason an Agent is paused: the Company's Budget once, then each Agent by name. */
export function budgetReasons(spend: Spend, names: Record<string, string>): string[] {
  const reached = t.settings.budgets.reached

  if (spend.reached?.which === 'company') {
    return [reached.company]
  }

  return spend.pausedAgents.map(agent => reached.agent(names[agent] ?? agent))
}

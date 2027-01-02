import { t } from '../i18n'

const text = t.shell.wait

/** The model's own loading and reading lines: the app draws a bar from them, so they pass as they are. */
const BAR = /^[⏳⚙]\s*(?:loading|processing prompt)/i

/**
 * The engine's line about a wait on the model, in the person's words. Only the lines the app lets
 * through come here (`store/provider-wait.ts`); the engine writes them in `agent/turn_recovery*.py`,
 * `agent/chat_completion_wait_notice.py`, the stream monitors and `agent/turn_truncation.py`.
 * A line not known here says only that the model is waited for.
 */
export function waitWords(line: string): string {
  const value = line.trim()

  if (!value || BAR.test(value)) {
    return value
  }

  const busy = /retrying(?: automatically)? in (\d+)s/i.exec(value)

  if (busy) {
    return text.busy(Number(busy[1]))
  }

  if (/^⚠\s*no (?:output|response)/i.test(value)) {
    return text.quiet
  }

  if (/^↻\s*model returned/i.test(value)) {
    return text.noAnswer
  }

  if (/^⏳\s*still waiting on/i.test(value)) {
    const again = /auto-reconnect:.*?\bin (\d+)s/i.exec(value)

    return again ? text.connectingIn(Number(again[1])) : text.still
  }

  return text.waiting
}

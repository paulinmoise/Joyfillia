import { describe, expect, it } from 'vitest'

import { waitWords } from './waitWords'

// The engine's own lines, as it writes them (agent/turn_recovery_autorecover.py, turn_recovery.py,
// chat_completion_wait_notice.py, chat_completion_stream_monitor.py, chat_completion_nonstream.py, turn_truncation.py).
describe('the words for a wait on the model', () => {
  it.each([
    ['⏳ Provider temporarily unavailable — retrying automatically in 5s (cycle 1/5); press Esc to stop', 'The model is busy. Trying again in 5 seconds.'],
    ['⏳ waiting on provider — retrying in 1s (attempt 1/3)', 'The model is busy. Trying again in 1 second.'],
    ['⏳ rate limited — resets in 2m, retrying in 30s (attempt 2/3)', 'The model is busy. Trying again in 30 seconds.'],
    ['⏳ provider overloaded — resets in 1m, retrying in 15s (attempt 1/3)', 'The model is busy. Trying again in 15 seconds.'],
    ['⏳ waiting on some-model — 30s waiting for the first stream chunk', 'Waiting for the model.'],
    ['⏳ still waiting on some-model — 290s waiting for the first provider event (auto-reconnect: TTFB watchdog in 10s)', 'Still waiting for the model. Connecting again in 10 seconds.'],
    ['⏳ still waiting on some-model — 290s without stream events', 'Still waiting for the model.'],
    ['⚠ no output from provider for 900s — reconnecting...', 'The model has gone quiet. Connecting again.'],
    ['⚠ no response from provider in 900s — reconnecting...', 'The model has gone quiet. Connecting again.'],
    ['↻ model returned reasoning with no final answer — asking it to continue (1/3)', 'The model stopped before answering. Asking it to go on.'],
    ['⏳ rate limited', 'Waiting for the model.']
  ])('%s', (line, words) => {
    expect(waitWords(line)).toBe(words)
  })

  it.each(['', '⏳ loading Qwen into memory — 42% (responses start once the model is loaded)', '⚙ processing prompt — 31%'])(
    'leaves as it is: "%s"',
    line => {
      expect(waitWords(line)).toBe(line)
    }
  )
})

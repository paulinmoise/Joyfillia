import { useEffect, useState } from 'react'

import { t } from '../i18n'
import { IconCheck } from '../ui/components/icons'

import { askForTerminal, replyWork, useFromMessages, type ReplyWork as Work } from './thread'

const text = t.shell.reply

/** "Wrote 4 files · Ran 2 commands": only the parts that are not nothing. */
export function workLine(work: Work): string {
  return [
    work.wrote > 0 && text.wrote(work.wrote),
    work.ran > 0 && text.ran(work.ran),
    work.used > 0 && text.used(work.used),
    work.failed > 0 && text.failed(work.failed)
  ]
    .filter(Boolean)
    .join(' · ')
}

/**
 * Under an Agent's reply: what it wrote and ran, in one line, with "Show" for the steps
 * themselves (Hermes's own lines for each tool call, which JoyBot's skin folds away until asked
 * for: ui/chat.css). While the Agent is still at it, the line is dark and says what it is doing
 * now, with a way to the terminal.
 *
 * `ids` are the messages the reply is made of.
 */
export function ReplyWork({ ids }: { ids: readonly string[] }) {
  const key = ids.join('|')
  const read = useFromMessages(list => JSON.stringify(replyWork(list, ids)))
  const work = JSON.parse(read) as Work
  const [shown, setShown] = useState(false)

  // The steps belong to Hermes's own parts of each message of the reply: they are told to show.
  useEffect(() => {
    const roots = key
      .split('|')
      .map(id => document.querySelector(`[data-slot='aui_assistant-message-root'][data-message-id='${CSS.escape(id)}']`))
      .filter((root): root is Element => root !== null)

    roots.forEach(root => root.toggleAttribute('data-joybot-steps', shown))

    return () => roots.forEach(root => root.removeAttribute('data-joybot-steps'))
  }, [key, shown])

  if (work.now) {
    return (
      <div
        className="mt-1.5 ml-(--message-text-indent) flex max-w-[560px] items-center gap-3 rounded-row bg-ink py-2 pr-3.5 pl-4 text-on-ink"
        data-slot="joybot-reply-work"
        role="status"
      >
        <span className="min-w-0 flex-1 truncate font-mono text-small">{work.now}</span>
        <button className="shrink-0 text-small font-bold underline underline-offset-2" onClick={askForTerminal} type="button">
          {text.terminal}
        </button>
      </div>
    )
  }

  const line = workLine(work)

  if (!line) {
    return null
  }

  return (
    <div
      className="mt-1.5 ml-(--message-text-indent) flex w-fit max-w-full items-center gap-2 rounded-row bg-ink/6 py-1.5 pr-3.5 pl-3 text-small text-ink"
      data-slot="joybot-reply-work"
    >
      {/* The tick says it all went through: not shown when a step did not. */}
      {work.failed === 0 && <IconCheck className="shrink-0 text-ok-ink" size={14} />}
      <span className="min-w-0 truncate font-semibold">{line}</span>
      <button aria-expanded={shown} className="shrink-0 font-bold underline underline-offset-2" onClick={() => setShown(now => !now)} type="button">
        {shown ? text.hide : text.show}
      </button>
    </div>
  )
}

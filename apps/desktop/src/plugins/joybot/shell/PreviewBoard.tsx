import { PreviewTab } from '@hermes/plugin-sdk'
import { type ReactNode, Suspense, useEffect, useRef, useState } from 'react'

import { t } from '../i18n'

import type { PreviewSize } from './Bar'

const text = t.shell.panel

/** How the preview shows its pages: one at a time, or every one side by side (stage 6, phase 10). */
export type PreviewView = 'board' | 'one'

/** A page open in the preview, as the board names it. */
export interface BoardPage {
  id: string
  label: string
}

/** The page every frame is drawn at, per size: tablet and phone as the one-page preview (Sidebar.tsx). */
const PAGE: Record<PreviewSize, { width: number; height: number }> = {
  desktop: { width: 1280, height: 800 },
  tablet: { width: 820, height: 1180 },
  phone: { width: 390, height: 844 }
}

/** The title strip above each page, in px; it is part of the frame that is scaled. */
const STRIP = 44

/** The board's padding, in px (`p-4`): taken off the height the frames may use. */
const GAP = 16

/**
 * The one scale every frame is drawn at: down to the height there is, never above the page's own
 * size. A height not measured yet, or not a number to trust, draws the frames at their own size.
 */
export function boardScale(pageHeight: number, room: number): number {
  if (!Number.isFinite(room) || room <= 0 || !Number.isFinite(pageHeight) || pageHeight <= 0) {
    return 1
  }

  return Math.min(1, room / pageHeight)
}

/**
 * The preview board: every open page side by side, left to right, each in a frame with its title,
 * all at the size chosen for the board and scaled down together to the card's height, with a
 * scroll across when they do not fit. Pressing a frame's title hands that page back to be shown alone.
 */
export function PreviewBoard({ onPick, pages, size }: { onPick: (pageId: string) => void; pages: readonly BoardPage[]; size: PreviewSize }) {
  const board = useRef<HTMLDivElement>(null)
  const [room, setRoom] = useState(0)
  const { width, height } = PAGE[size]

  useEffect(() => {
    const element = board.current

    if (!element || typeof ResizeObserver === 'undefined') {
      return
    }

    const measure = () => setRoom(element.clientHeight - 2 * GAP)
    const watch = new ResizeObserver(measure)

    measure()
    watch.observe(element)

    return () => watch.disconnect()
  }, [])

  const scale = boardScale(height + STRIP, room)

  return (
    <div aria-label={text.preview.board} className="flex min-h-0 flex-1 gap-4 overflow-x-auto overflow-y-hidden p-4" data-joy-preview-board="" ref={board}>
      {pages.map(page => (
        // The frame keeps the room of its scaled size; the page inside is drawn at its own size.
        <div className="shrink-0" key={page.id} style={{ width: width * scale, height: (height + STRIP) * scale }}>
          <div
            aria-label={page.label}
            className="flex origin-top-left flex-col overflow-hidden rounded-row border-[1.5px] border-white bg-white shadow-sm"
            data-joy-board-frame=""
            data-width={width}
            role="group"
            style={{ width, height: height + STRIP, transform: `scale(${scale})`, ['--joy-preview-width' as string]: `${width}px` }}
          >
            <button
              aria-label={text.preview.alone(page.label)}
              className="flex shrink-0 items-center truncate border-b border-ink/8 px-4 text-left text-body font-bold hover:bg-ink/4"
              onClick={() => onPick(page.id)}
              style={{ height: STRIP }}
              type="button"
            >
              {page.label}
            </button>
            <div className="flex min-h-0 flex-1 flex-col" data-joy-preview="">
              <Suspense fallback={<Quiet>{text.loading}</Quiet>}>
                <PreviewTab tabId={page.id} />
              </Suspense>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

function Quiet({ children }: { children: ReactNode }) {
  return <p className="m-auto max-w-[320px] px-6 py-10 text-center text-body text-ink-soft">{children}</p>
}

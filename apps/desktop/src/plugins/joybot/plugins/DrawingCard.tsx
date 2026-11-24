// The drawing card (stage 6, phase 6): "Here is how it will look", above the message box, as the Boss strip's card. On
// the left the picture of the draft's first page, 240 px wide; on the right the plugin's name, one line of what it
// does, "Build it" and "Change something". The name and the line are an Agent's words about someone else's code:
// drawn as text and cut. The picture is taken only as a picture held in memory, never an address to fetch.
import { pluginBuilds as words } from '../i18n/en/plugins'
import { Button } from '../ui/components/Button'

import { cut, MAX } from './api'

const PICTURE = /^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/]+={0,2}$/

/** Only a picture held in memory: a data URL of a picture, never an address on a network or a disk. */
export function isDrawingPicture(src: unknown): src is string {
  return typeof src === 'string' && src.length <= 4 * 1024 * 1024 && PICTURE.test(src)
}

export function DrawingCard({
  does,
  name,
  onBuild,
  onChange,
  picture
}: {
  does: string
  name: string
  onBuild: () => void
  onChange: () => void
  picture: string
}) {
  const shownName = cut(name, MAX.name)

  return (
    <section
      aria-label={words.drawing.label}
      className="mx-auto mb-2 flex w-full max-w-[720px] items-center gap-4 rounded-group border-[1.5px] border-white bg-white/70 p-3 text-ink"
      data-joy-drawing-card=""
    >
      {isDrawingPicture(picture) ? (
        <img alt={words.drawing.picture(shownName)} className="w-[240px] shrink-0 rounded-group bg-white" src={picture} />
      ) : (
        <span aria-hidden className="h-[150px] w-[240px] shrink-0 rounded-group bg-ink/6" />
      )}
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <span className="text-small font-bold text-ink-soft">{words.drawing.label}</span>
        <span className="truncate text-body-lg font-bold">{shownName}</span>
        <span className="text-body text-ink-soft">{cut(does, MAX.description)}</span>
        <div className="mt-2 flex gap-2">
          <Button onClick={onBuild} size="md">
            {words.drawing.build}
          </Button>
          <Button onClick={onChange} size="md" variant="outline">
            {words.drawing.change}
          </Button>
        </div>
      </div>
    </section>
  )
}

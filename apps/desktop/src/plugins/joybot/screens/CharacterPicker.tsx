import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Mascot } from '../ui/mascots/Mascot'
import { MASCOT_NAMES, type MascotName } from '../ui/mascots/names'

const text = t.shell.look

/** The eight characters an Agent can wear, as one group of radio buttons. */
export function CharacterPicker({ onChange, value }: { onChange: (mascot: MascotName) => void; value: MascotName }) {
  return (
    <fieldset className="flex min-w-0 flex-1 flex-col gap-2.5">
      <legend className="mb-2.5 text-small font-bold text-ink-soft">{text.characters}</legend>
      <div className="grid grid-cols-4 gap-2.5">
        {MASCOT_NAMES.map(option => (
          <label
            className={cn(
              'flex aspect-square cursor-pointer items-center justify-center rounded-card border-[1.5px] transition-colors',
              'has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ink',
              option === value ? 'border-ink bg-white/70' : 'border-transparent hover:bg-ink/6'
            )}
            key={option}
          >
            <input
              aria-label={text.mascots[option]}
              checked={option === value}
              className="sr-only"
              name="character"
              onChange={() => onChange(option)}
              type="radio"
              value={option}
            />
            <Mascot detail="full" name={option} size={64} />
          </label>
        ))}
      </div>
    </fieldset>
  )
}

/** The look of a text field in the dialogs that name an Agent. */
export const AGENT_FIELD =
  'glass-field h-11 rounded-field px-3.5 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink'

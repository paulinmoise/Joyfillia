import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Mascot } from '../ui/mascots/Mascot'
import { MASCOT_NAMES, type MascotName } from '../ui/mascots/names'

const text = t.shell.look

/** The eight characters an Agent can wear, as one group of radio buttons. A character another
 *  Agent wears (`worn`: its name by character) cannot be chosen, unless every one is worn. */
export function CharacterPicker({
  onChange,
  value,
  worn = {}
}: {
  onChange: (mascot: MascotName) => void
  value: MascotName
  worn?: Partial<Record<MascotName, string>>
}) {
  const allWorn = MASCOT_NAMES.every(option => option === value || worn[option])
  const taken = (option: MascotName) => (!allWorn && option !== value ? worn[option] : undefined)

  return (
    <fieldset className="flex min-w-0 flex-1 flex-col gap-2.5">
      <legend className="mb-2.5 text-small font-bold text-ink-soft">{text.characters}</legend>
      <div className="grid grid-cols-4 gap-2.5">
        {MASCOT_NAMES.map(option => (
          <label
            className={cn(
              'relative flex aspect-square items-center justify-center rounded-card border-[1.5px] transition-colors',
              'has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ink',
              option === value ? 'border-ink bg-white/70' : 'border-transparent',
              taken(option) ? 'cursor-not-allowed opacity-40' : option === value ? 'cursor-pointer' : 'cursor-pointer hover:bg-ink/6'
            )}
            key={option}
          >
            <input
              aria-label={taken(option) ? text.wornBy(text.mascots[option], taken(option) ?? '') : text.mascots[option]}
              checked={option === value}
              className="sr-only"
              disabled={taken(option) !== undefined}
              name="character"
              onChange={() => onChange(option)}
              type="radio"
              value={option}
            />
            <Mascot detail="full" name={option} size={64} />
            {taken(option) && <span className="absolute inset-x-1 bottom-1 truncate text-center text-caption font-bold">{taken(option)}</span>}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

/** The look of a text field in the dialogs that name an Agent. */
export const AGENT_FIELD =
  'glass-field h-11 rounded-field px-3.5 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink'

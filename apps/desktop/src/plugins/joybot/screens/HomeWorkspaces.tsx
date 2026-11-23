import { dollars } from '../books/model'
import type { WorkspaceRow } from '../home'
import { t } from '../i18n'
import { freeLine } from '../licence/model'
import { openGetPro } from '../licence/proDialog'
import { useLicence } from '../licence/useLicence'
import { showPlace } from '../shell/place'
import { cn } from '../ui/cn'
import { AGENT_BG, AGENT_ON } from '../ui/components/agentColor'
import { AlertBadge, StatusDot } from '../ui/components/Badge'

const text = t.home.workspaces

/**
 * Home's list of Workspaces: each with its tile, how many Agents it has, the one the Owner should
 * hear about, and what it spent today. A row shows that Workspace in the list beside the rail.
 */
export function HomeWorkspaces({ rows }: { rows: WorkspaceRow[] }) {
  // Asked again when a Workspace is made, so the line moves with the list.
  const licence = useLicence(rows.length)

  if (rows.length === 0) {
    return <p className="border-t border-ink/12 pt-3 text-body text-ink-soft">{text.none}</p>
  }

  const line = freeLine(licence)
  const full = licence?.workspaces.sentence ?? null

  return (
    <>
    <ul className="-mx-2 flex flex-col">
      {rows.map(row => (
        <li className="border-t border-ink/12 first:border-t-0" key={row.id}>
          <button
            aria-label={text.show(row.name)}
            className="flex w-full items-center gap-3 rounded-row px-2 py-3 text-left hover:bg-ink/6"
            onClick={() => showPlace(row.id)}
            type="button"
          >
            <span className="relative shrink-0">
              <span
                className={cn(
                  'flex size-10 items-center justify-center rounded-full font-display text-[17px] font-semibold',
                  row.tint ? cn(AGENT_BG[row.tint], AGENT_ON[row.tint]) : 'bg-ink text-on-ink'
                )}
              >
                {row.name.charAt(0).toUpperCase()}
              </span>
              {row.about?.state === 'needs-owner' && <AlertBadge className="absolute -top-1 -right-1 ring-2 ring-white/80" />}
              {row.about?.state === 'working' && <StatusDot className="absolute right-0 bottom-0 size-2.5 bg-ok ring-2 ring-white/80" />}
            </span>
            <span className="flex min-w-0 flex-1 flex-col gap-0.5">
              <span className="truncate text-body-lg leading-[21px] font-bold">{row.name}</span>
              <span className="truncate text-small text-ink-quiet">
                {text.agents(row.members)}
                {row.about && (
                  <>
                    {' · '}
                    <span className={cn(row.about.state === 'needs-owner' && 'font-bold text-ink')}>
                      {row.about.state === 'needs-owner' ? text.waits(row.about.name) : text.atWork(row.about.name)}
                    </span>
                  </>
                )}
              </span>
            </span>
            {/* Only an amount that was counted is shown. */}
            {row.spent !== null && (
              <span aria-label={text.spentToday(dollars(row.spent))} className="shrink-0 self-start pt-0.5 text-small text-ink-soft tabular-nums">
                {dollars(row.spent)}
              </span>
            )}
          </button>
        </li>
      ))}
    </ul>
    {/* Free's line, as drawn on JF-04: where the Owner stands, and Pro once no more may be made. */}
    {line && (
      <p className="flex items-baseline justify-between gap-3 border-t border-ink/12 pt-3 text-body text-ink-soft">
        <span>{line}</span>
        {full && (
          <button className="shrink-0 font-bold text-ink" onClick={() => openGetPro(full)} type="button">
            {t.licence.seePro}
          </button>
        )}
      </p>
    )}
    </>
  )
}

// Home's line in "Needs you" (brief 372): the Brain has a question. The night's questions and the changed
// notes are answered on the Brain screen; one press goes there.
import { goTo } from '../hermes'
import { t } from '../i18n'
import { setPlace } from '../shell/place'
import { Button } from '../ui/components/Button'

const text = t.brain.home

export function BrainAsks({ count }: { count: number }) {
  const open = () => {
    // With no Workspace chosen the Brain opens on the List, which shows everything that waits.
    setPlace('home')
    goTo('/brain')
  }

  return (
    <li className="flex flex-col items-start gap-2 border-t border-line py-3.5 last:pb-0">
      <p className="text-body-lg leading-[21px] font-bold">{text.asks(count)}</p>
      <Button onClick={open}>{text.open}</Button>
    </li>
  )
}

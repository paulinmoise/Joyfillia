// JoyBot's own icon set, drawn for these screens on a 24 x 24 grid.
// Icons take their colour from the text colour (`currentColor`).
import type { ReactNode, SVGProps } from 'react'

import { cn } from '../cn'

export type IconProps = Omit<SVGProps<SVGSVGElement>, 'children'> & {
  /** Width and height in px. */
  size?: number
}

type BaseProps = IconProps & { children: ReactNode; defaultStroke?: number }

function Svg({ size = 18, className, children, defaultStroke = 2, strokeWidth, ...rest }: BaseProps) {
  return (
    <svg
      aria-hidden
      className={cn('inline-block shrink-0', className)}
      fill="none"
      height={size}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={strokeWidth ?? defaultStroke}
      viewBox="0 0 24 24"
      width={size}
      {...rest}
    >
      {children}
    </svg>
  )
}

/** Home: four tiles. Solid. */
export function IconGrid(props: IconProps) {
  return (
    <Svg {...props} fill="currentColor" stroke="none">
      <rect height="8" rx="2.5" width="8" x="3" y="3" />
      <rect height="8" rx="2.5" width="8" x="13" y="3" />
      <rect height="8" rx="2.5" width="8" x="3" y="13" />
      <rect height="8" rx="2.5" width="8" x="13" y="13" />
    </Svg>
  )
}

export function IconAgents(props: IconProps) {
  return (
    <Svg {...props}>
      <circle cx="9" cy="8" r="3.4" />
      <path d="M2.8 19.2c0-3.1 2.8-5.2 6.2-5.2s6.2 2.1 6.2 5.2" />
      <circle cx="17.2" cy="9" r="2.5" />
      <path d="M17.8 14.2c2.1.5 3.4 2.2 3.4 4.4" />
    </Svg>
  )
}

export function IconRooms(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M5 5h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-7l-5 4v-4H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z" />
      <path d="M8 10h8M8 13.2h5" strokeWidth={1.8} />
    </Svg>
  )
}

export function IconApprovals(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M12 3l7.5 3v5.6c0 4.4-3 7.9-7.5 9.4-4.5-1.5-7.5-5-7.5-9.4V6L12 3z" />
      <path d="M8.6 12.2l2.5 2.5 4.4-4.9" />
    </Svg>
  )
}

/** A tray: the Inbox. */
export function IconInbox(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M4 13l2.4-7.2A2.6 2.6 0 0 1 8.9 4h6.2a2.6 2.6 0 0 1 2.5 1.8L20 13v4.4a2.6 2.6 0 0 1-2.6 2.6H6.6A2.6 2.6 0 0 1 4 17.4V13z" />
      <path d="M4 13h4.4l1.2 2.4h4.8l1.2-2.4H20" />
    </Svg>
  )
}

export function IconBrain(props: IconProps) {
  return (
    <Svg defaultStroke={1.9} {...props}>
      <path d="M9.5 4.2a3 3 0 0 0-3 3 3 3 0 0 0-2 5.2 3.2 3.2 0 0 0 2.2 5 2.8 2.8 0 0 0 5.3-.9V6.7a2.5 2.5 0 0 0-2.5-2.5z" />
      <path d="M14.5 4.2a3 3 0 0 1 3 3 3 3 0 0 1 2 5.2 3.2 3.2 0 0 1-2.2 5 2.8 2.8 0 0 1-5.3-.9" />
    </Svg>
  )
}

/** The Company. Solid. */
export function IconHome(props: IconProps) {
  return (
    <Svg {...props} fill="currentColor" stroke="none">
      <path d="M4 11l8-7 8 7v8a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z" />
    </Svg>
  )
}

export function IconSun(props: IconProps) {
  return (
    <Svg defaultStroke={2.2} {...props}>
      <circle cx="12" cy="12" r="4.2" />
      <path d="M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8" />
    </Svg>
  )
}

/** Two arrows that go round: a Loop (JF-21). */
export function IconLoop(props: IconProps) {
  return (
    <Svg defaultStroke={2.2} {...props}>
      <path d="M4 11V9a3 3 0 0 1 3-3h13M17 3l3 3-3 3M20 13v2a3 3 0 0 1-3 3H4M7 21l-3-3 3-3" />
    </Svg>
  )
}

export function IconCalendar(props: IconProps) {
  return (
    <Svg defaultStroke={2.2} {...props}>
      <rect height="15.5" rx="3" width="17" x="3.5" y="5" />
      <path d="M3.5 10h17M8 3v4M16 3v4" />
    </Svg>
  )
}

export function IconChevronDown(props: IconProps) {
  return (
    <Svg defaultStroke={2.2} {...props}>
      <path d="M6 9l6 6 6-6" />
    </Svg>
  )
}

export function IconMic(props: IconProps) {
  return (
    <Svg defaultStroke={1.8} {...props}>
      <rect height="11" rx="3" width="6" x="9" y="3" />
      <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" />
    </Svg>
  )
}

export function IconArrowUp(props: IconProps) {
  return (
    <Svg defaultStroke={2.4} {...props}>
      <path d="M12 19V5M6 11l6-6 6 6" />
    </Svg>
  )
}

export function IconSearch(props: IconProps) {
  return (
    <Svg defaultStroke={1.8} {...props}>
      <circle cx="11" cy="11" r="6.5" />
      <path d="M16 16l4.5 4.5" />
    </Svg>
  )
}

export function IconDoc(props: IconProps) {
  return (
    <Svg defaultStroke={1.8} {...props}>
      <rect height="18" rx="2.5" width="14" x="5" y="3" />
      <path d="M8.5 8h7M8.5 12h7M8.5 16h4" />
    </Svg>
  )
}

export function IconMail(props: IconProps) {
  return (
    <Svg defaultStroke={1.8} {...props}>
      <rect height="14" rx="3" width="18" x="3" y="5" />
      <path d="M4 7.5l8 6 8-6" />
    </Svg>
  )
}

export function IconPlus(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M12 5v14M5 12h14" />
    </Svg>
  )
}

/** Three dots. Solid. */
export function IconMore(props: IconProps) {
  return (
    <Svg {...props} fill="currentColor" stroke="none">
      <circle cx="5" cy="12" r="1.8" />
      <circle cx="12" cy="12" r="1.8" />
      <circle cx="19" cy="12" r="1.8" />
    </Svg>
  )
}

/** A four-point star, for "something new was learned". Solid. */
export function IconSparkle(props: IconProps) {
  return (
    <Svg {...props} fill="currentColor" stroke="none">
      <path d="M12 2l2.6 7.4L22 12l-7.4 2.6L12 22l-2.6-7.4L2 12l7.4-2.6L12 2z" />
    </Svg>
  )
}

export function IconCheck(props: IconProps) {
  return (
    <Svg defaultStroke={2.4} {...props}>
      <path d="M5 12.5l4.5 4.5L19 7.5" />
    </Svg>
  )
}

export function IconClose(props: IconProps) {
  return (
    <Svg defaultStroke={2.2} {...props}>
      <path d="M6 6l12 12M18 6L6 18" />
    </Svg>
  )
}

/** The Vault: a closed padlock. */
export function IconLock(props: IconProps) {
  return (
    <Svg {...props}>
      <rect height="10" rx="2.5" width="15" x="4.5" y="10.5" />
      <path d="M8 10.5V7.5a4 4 0 0 1 8 0v3" />
    </Svg>
  )
}

/** Read only: an eye (drawing JF-32). */
export function IconEye(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12Z" />
      <circle cx="12" cy="12" r="2.75" />
    </Svg>
  )
}

/** Settings: three sliders. */
export function IconPencil(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M4 20l1-4.5L16.5 4a2.1 2.1 0 0 1 3 3L8 18.5 4 20z" />
      <path d="M14.5 6l3 3" />
    </Svg>
  )
}

export function IconSettings(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M4 7h9M17 7h3M4 12h3M11 12h9M4 17h11M19 17h1" />
      <circle cx="15" cy="7" r="2" />
      <circle cx="9" cy="12" r="2" />
      <circle cx="17" cy="17" r="2" />
    </Svg>
  )
}

/** A window with a bar across its top: the preview. */
export function IconPreview(props: IconProps) {
  return (
    <Svg {...props}>
      <rect height="15" rx="2.5" width="18" x="3" y="4.5" />
      <path d="M3 9h18" />
    </Svg>
  )
}

export function IconFolder(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M3.5 7.5a2 2 0 0 1 2-2h3.6l2 2.2h7.4a2 2 0 0 1 2 2v7.8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z" />
    </Svg>
  )
}

/** A prompt and a line: the terminal. */
export function IconTerminal(props: IconProps) {
  return (
    <Svg defaultStroke={2.2} {...props}>
      <path d="M5 7l5 5-5 5M12.5 17H19" />
    </Svg>
  )
}

/** Four corners pulled out: fill the window. */
export function IconFill(props: IconProps) {
  return (
    <Svg defaultStroke={2.2} {...props}>
      <path d="M9 4.5H4.5V9M15 4.5h4.5V9M9 19.5H4.5V15M15 19.5h4.5V15" />
    </Svg>
  )
}

/** A star. `filled` when the thing is starred. */
export function IconStar({ filled, ...props }: IconProps & { filled?: boolean }) {
  return (
    <Svg {...props} fill={filled ? 'currentColor' : 'none'}>
      <path d="M12 3.6l2.5 5.2 5.7.8-4.1 4 1 5.7-5.1-2.7-5.1 2.7 1-5.7-4.1-4 5.7-.8z" />
    </Svg>
  )
}

/** A page with a folded corner: a file. */
export function IconFile(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M7 3.5h7l4 4v12a1.5 1.5 0 0 1-1.5 1.5h-9.5A1.5 1.5 0 0 1 5.5 19.5V5A1.5 1.5 0 0 1 7 3.5z" />
      <path d="M14 3.5v4h4" />
    </Svg>
  )
}

/** A frame with a hill in it: a picture. */
export function IconPicture(props: IconProps) {
  return (
    <Svg {...props}>
      <rect height="15" rx="2.5" width="18" x="3" y="4.5" />
      <path d="M3.5 16l4.5-4.5 4 4 3-3 5 5" />
    </Svg>
  )
}

/** A closed book: the Library. */
export function IconBook(props: IconProps) {
  return (
    <Svg {...props}>
      <path d="M6.5 3.5h11A1.5 1.5 0 0 1 19 5v14.5a1 1 0 0 1-1 1H7a2.5 2.5 0 0 1-2.5-2.5V5.5A2 2 0 0 1 6.5 3.5z" />
      <path d="M4.5 18A2.5 2.5 0 0 1 7 15.5h12" />
      <path d="M9 8h6" />
    </Svg>
  )
}

/** The Boss of a team (JF-02's bar). Outline. */
export function IconCrown(props: IconProps) {
  return (
    <Svg defaultStroke={2} {...props}>
      <path d="M4 17.5h16M4.5 17.5L3.5 8l5 4 3.5-6 3.5 6 5-4-1 9.5" />
    </Svg>
  )
}

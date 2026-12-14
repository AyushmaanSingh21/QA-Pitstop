import type { ReactNode } from 'react'

type Art = 'no-runs' | 'all-clear' | 'disconnected' | 'in-progress'

/** Illustrated empty or waiting state: one picture, a title and one line of copy. */
export function EmptyState({ art, title, children, compact = false }: { art: Art; title: string; children?: ReactNode; compact?: boolean }) {
  return (
    <div className={'empty-state ' + art + (compact ? ' compact' : '')}>
      <img src={'/art/v2/states/' + art + '.png'} alt="" />
      <div>
        <strong>{title}</strong>
        {children && <p>{children}</p>}
      </div>
    </div>
  )
}

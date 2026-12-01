import { useEffect, useRef } from 'react'
import type { Role } from '../inspection/model'
import { useSession, current } from '../inspection/store'

export type Selection = Role | 'car'
export default function Garage({ onSelect }: { onSelect:(actor:Selection)=>void }) {
  const host = useRef<HTMLDivElement>(null)
  const select = useRef(onSelect)
  select.current = onSelect
  useEffect(() => {
    let disposed = false
    let game:import('phaser').Game | undefined
    void import('./scene').then(({ createGarage }) => {
      if (!disposed && host.current) game = createGarage(host.current, actor => select.current(actor), () => {
        const state = useSession.getState()
        return { ...current(state), playing:state.playing, speed:state.speed }
      })
    })
    return () => { disposed = true; game?.destroy(true) }
  },[])
  return <div className="garage-canvas" ref={host} role="img" aria-label="Interactive pixel-art workshop with a teal car in the central bay. Garage controls are also available in the crew roster and job summary." />
}


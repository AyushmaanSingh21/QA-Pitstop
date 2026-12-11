import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { X } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'

export function Dialog({
  title,
  close,
  children,
  docked = false,
}: {
  title: string
  close: () => void
  docked?: boolean
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const dock = docked ? document.getElementById('workshop-inspector') : null
  const reduced = useReducedMotion()
  useEffect(() => {
    const node = ref.current!
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null
    if (dock) node.show()
    else node.showModal()
    return () => {
      node.close()
      previous?.focus()
    }
  }, [dock])
  useEffect(() => {
    if (!dock) return
    function escape(event: KeyboardEvent) {
      if (event.key === 'Escape') close()
    }
    document.addEventListener('keydown', escape)
    return () => document.removeEventListener('keydown', escape)
  }, [dock, close])
  const panel = (
    <dialog
      className={dock ? 'docked-inspector' : undefined}
      ref={ref}
      aria-labelledby="dialog-title"
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
      onClick={(e) => {
        if (!dock && e.target === ref.current) close()
      }}
    >
      <motion.div
        className="dialog-inner"
        initial={{ opacity: 0, y: reduced ? 0 : 8 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <header className="dialog-head">
          <h2 id="dialog-title">{title}</h2>
          <button className="icon-btn" aria-label="Close dialog" onClick={close}>
            <X size={18} />
          </button>
        </header>
        {children}
      </motion.div>
    </dialog>
  )
  return dock ? createPortal(panel, dock) : panel
}

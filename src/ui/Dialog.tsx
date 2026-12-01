import { useEffect, useRef, type ReactNode } from 'react'
import { X } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'

export function Dialog({
  title,
  close,
  children,
}: {
  title: string
  close: () => void
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const reduced = useReducedMotion()
  useEffect(() => {
    const node = ref.current!
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null
    node.showModal()
    return () => {
      node.close()
      previous?.focus()
    }
  }, [])
  return (
    <dialog
      ref={ref}
      aria-labelledby="dialog-title"
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
      onClick={(e) => {
        if (e.target === ref.current) close()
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
}

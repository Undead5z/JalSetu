import { X } from 'lucide-react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { useId } from 'react'
import type { ReactNode } from 'react'
import { useFocusTrap } from '../../hooks/useFocusTrap'
import { IconButton } from './Button'

type OverlayProps = { open: boolean; onClose: () => void; title: string; children: ReactNode }

export function ConfirmationDialog({ open, onClose, title, children }: OverlayProps) {
  const reduceMotion = useReducedMotion()
  const dialogRef = useFocusTrap<HTMLElement>(open, onClose)
  const titleId = useId()
  return <AnimatePresence>{open && <div className="js-overlay" role="presentation" onMouseDown={onClose}><motion.section ref={dialogRef} role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1} className="js-dialog" initial={reduceMotion ? false : { opacity: 0, scale: .97 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: .97 }} transition={{ duration: .2 }} onMouseDown={(event) => event.stopPropagation()}><header><h2 id={titleId}>{title}</h2><IconButton label="Close dialog" data-autofocus onClick={onClose}><X size={18}/></IconButton></header>{children}</motion.section></div>}</AnimatePresence>
}

export function SlideOverPanel({ open, onClose, title, children }: OverlayProps) {
  const reduceMotion = useReducedMotion()
  const panelRef = useFocusTrap<HTMLElement>(open, onClose)
  const titleId = useId()
  return <AnimatePresence>{open && <div className="js-overlay" role="presentation" onMouseDown={onClose}><motion.aside ref={panelRef} role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1} className="js-slide-over" initial={reduceMotion ? false : { opacity: 0, x: 32 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 32 }} transition={{ duration: .26 }} onMouseDown={(event) => event.stopPropagation()}><header><h2 id={titleId}>{title}</h2><IconButton label="Close panel" data-autofocus onClick={onClose}><X size={18}/></IconButton></header>{children}</motion.aside></div>}</AnimatePresence>
}

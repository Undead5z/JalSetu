import { useEffect, useRef } from 'react'
import type { RefObject } from 'react'

const focusableSelector = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

/** Focuses a dialog panel, constrains Tab navigation, restores focus, and handles Escape. */
export function useFocusTrap<T extends HTMLElement>(active: boolean, onClose: () => void): RefObject<T> {
  const containerRef = useRef<T>(null)
  const previouslyFocused = useRef<HTMLElement | null>(null)

  useEffect(() => {
    if (!active) return
    previouslyFocused.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const container = containerRef.current
    const focusInitial = () => (container?.querySelector<HTMLElement>('[data-autofocus]') ?? container)?.focus()
    const frame = window.requestAnimationFrame(focusInitial)
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { event.preventDefault(); onClose(); return }
      if (event.key !== 'Tab' || !container) return
      const focusable = [...container.querySelectorAll<HTMLElement>(focusableSelector)].filter((element) => !element.hasAttribute('disabled'))
      if (focusable.length === 0) { event.preventDefault(); container.focus(); return }
      const first = focusable[0]; const last = focusable[focusable.length - 1]
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus() }
      if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus() }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => { window.cancelAnimationFrame(frame); document.body.style.overflow = previousOverflow; document.removeEventListener('keydown', onKeyDown); previouslyFocused.current?.focus() }
  }, [active, onClose])
  return containerRef
}

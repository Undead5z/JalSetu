import type { ReactNode } from 'react'
import { motion, useReducedMotion } from 'motion/react'

type Children = { children: ReactNode; className?: string }

export function SectionReveal({ children, className }: Children) {
  const reduceMotion = useReducedMotion()
  return <motion.section className={className} initial={reduceMotion ? false : { opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.18 }} transition={{ duration: 0.58, ease: [0.22, 1, 0.36, 1] }}>{children}</motion.section>
}

export function StaggerContainer({ children, className }: Children) {
  const reduceMotion = useReducedMotion()
  return <motion.div className={className} initial="hidden" whileInView="visible" viewport={{ once: true, amount: 0.12 }} variants={{ hidden: {}, visible: { transition: { staggerChildren: reduceMotion ? 0 : 0.1 } } }}>{children}</motion.div>
}

export function StaggerItem({ children, className }: Children) {
  const reduceMotion = useReducedMotion()
  return <motion.div className={className} variants={{ hidden: reduceMotion ? { opacity: 1 } : { opacity: 0, y: 18 }, visible: { opacity: 1, y: 0, transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] } } }}>{children}</motion.div>
}

import { AlertCircle, DatabaseZap, Inbox, LoaderCircle } from 'lucide-react'
import type { ReactNode } from 'react'

export function SkeletonLoader({ className = '' }: { className?: string }) { return <div className={`js-skeleton ${className}`} aria-label="Loading" role="status" /> }

export function EmptyState({ title, description, action }: { title: string; description: string; action?: ReactNode }) { return <section className="js-state"><Inbox size={28} aria-hidden="true"/><h2>{title}</h2><p>{description}</p>{action}</section> }

export function ErrorState({ title = 'Unable to load this view', description, action }: { title?: string; description: string; action?: ReactNode }) { return <section className="js-state js-state--error" role="alert"><AlertCircle size={28} aria-hidden="true"/><h2>{title}</h2><p>{description}</p>{action}</section> }

export function ProcessingState({ label = 'Processing dataset' }: { label?: string }) { return <div className="inline-flex items-center gap-2 text-sm text-muted"><LoaderCircle className="animate-spin text-teal" size={16}/><span>{label}</span></div> }

export function SourceBadge({ children }: { children: ReactNode }) { return <span className="js-source-badge"><DatabaseZap size={13} aria-hidden="true"/>{children}</span> }

export function QualityIndicator({ label, tone = 'neutral' }: { label: string; tone?: 'neutral' | 'verified' | 'warning' }) { return <span className={`js-quality js-quality--${tone}`}><span aria-hidden="true"/>{label}</span> }

export function ToastNotification({ message, tone = 'neutral' }: { message: string; tone?: 'neutral' | 'success' | 'error' }) { return <div className={`fixed bottom-5 right-5 z-[70] rounded-[10px] border bg-white px-4 py-3 text-sm shadow-lg ${tone === 'error' ? 'text-danger' : tone === 'success' ? 'text-emerald' : 'text-navy'}`} role="status">{message}</div> }

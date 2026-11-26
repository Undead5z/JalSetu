import type { ReactNode } from 'react'

export function Card({ children, className = '', interactive = false }: { children: ReactNode; className?: string; interactive?: boolean }) { return <section className={`js-card ${interactive ? 'js-card--interactive' : ''} ${className}`}>{children}</section> }

export function MetricCard({ label, value, detail, accent = 'teal' }: { label: string; value: string; detail: string; accent?: 'teal' | 'blue' | 'amber' | 'purple' }) { return <Card className="js-metric-card"><span className={`js-metric-card__bar js-metric-card__bar--${accent}`} /><p>{label}</p><strong className="tabular-nums">{value}</strong><small>{detail}</small></Card> }

export function ChartContainer({ title, unit, children, actions }: { title: string; unit?: string; children: ReactNode; actions?: ReactNode }) { return <Card className="js-chart"><header><div><h2>{title}</h2>{unit && <p>{unit}</p>}</div>{actions}</header><div className="js-chart__body">{children}</div></Card> }

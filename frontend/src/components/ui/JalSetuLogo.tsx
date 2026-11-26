import type { SVGProps } from 'react'

type LogoProps = SVGProps<SVGSVGElement> & { compact?: boolean; light?: boolean }

/** Original JalSetu mark: a waterway joining two banks, with a measured data point. */
export function JalSetuLogo({ compact = false, light = false, className, ...props }: LogoProps) {
  const color = light ? '#FFFFFF' : '#12324A'
  return <span className={`inline-flex items-center gap-2.5 ${className ?? ''}`}><svg className="h-9 w-9 shrink-0" width="36" height="36" viewBox="0 0 36 36" fill="none" aria-hidden="true" {...props}><path d="M5 10.5c4.3 0 5.1 4.2 9.1 4.2s4.8-4.2 8.8-4.2 5 4.2 8.1 4.2" stroke="#087E8B" strokeWidth="3.2" strokeLinecap="round"/><path d="M5 20.8c4.3 0 5.1 4.2 9.1 4.2s4.8-4.2 8.8-4.2 5 4.2 8.1 4.2" stroke="#2563A6" strokeWidth="3.2" strokeLinecap="round"/><path d="M8 17.8h20" stroke={color} strokeWidth="2.2" strokeLinecap="round"/><circle cx="18" cy="17.8" r="3.1" fill="#16856D" stroke="white" strokeWidth="1.5"/></svg>{!compact && <span className="font-heading text-xl font-extrabold tracking-tight" style={{ color }}>JalSetu</span>}</span>
}

import { ArrowRight, LoaderCircle } from 'lucide-react'
import type { ButtonHTMLAttributes, ReactNode } from 'react'

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'ghost'; loading?: boolean; arrow?: boolean; children: ReactNode }

export function Button({ variant = 'primary', loading = false, arrow = false, className = '', children, disabled, ...props }: ButtonProps) {
  return <button className={`js-button js-button--${variant} ${className}`} disabled={disabled || loading} {...props}>{loading && <LoaderCircle className="animate-spin" size={16} aria-hidden="true"/>}<span>{children}</span>{arrow && !loading && <ArrowRight className="js-button__arrow" size={16} aria-hidden="true"/>}</button>
}

export function IconButton({ label, className = '', children, ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { label: string; children: ReactNode }) {
  return <button className={`js-icon-button ${className}`} aria-label={label} title={label} {...props}>{children}</button>
}

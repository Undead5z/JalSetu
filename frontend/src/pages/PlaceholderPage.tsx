type PlaceholderPageProps = { title: string; description: string }

export function PlaceholderPage({ title, description }: PlaceholderPageProps) {
  return <section className="max-w-3xl"><p className="mb-2 text-sm font-semibold uppercase tracking-wide text-teal">JalSetu workspace</p><h1 className="font-heading text-3xl font-bold text-navy">{title}</h1><div className="mt-6 rounded-xl border bg-white p-6"><p className="leading-7 text-muted">{description}</p><p className="mt-4 text-sm text-muted">This module is intentionally awaiting verified source data and its implementation does not present analytical results.</p></div></section>
}

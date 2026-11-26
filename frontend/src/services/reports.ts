const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'

export async function downloadEvidenceReport(payload: unknown): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/reports/evidence`, { method: 'POST', headers: { Accept: 'application/pdf', 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
  if (!response.ok) throw new Error('The report could not be generated. Verify the assessment evidence and retry.')
  const file = await response.blob()
  const url = URL.createObjectURL(file)
  const link = document.createElement('a')
  link.href = url
  const reportId = response.headers.get('X-Report-ID')
  link.download = reportId ? `${reportId}.pdf` : `jalsetu-evidence-report-${Date.now()}.pdf`
  link.click()
  URL.revokeObjectURL(url)
}

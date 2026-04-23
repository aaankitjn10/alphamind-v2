import type { AnalyseRequest, AnalysisResult } from '../types'

const BASE = import.meta.env.VITE_API_URL ?? ''

export async function runAnalysis(
  req: AnalyseRequest,
  onStep: (step: string) => void,
): Promise<AnalysisResult> {
  onStep('news')

  const res = await fetch(`${BASE}/analyse`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify(req),
  })

  if (!res.ok) {
    const err = await res.text().catch(() => 'Unknown error')
    throw new Error(`API ${res.status}: ${err.slice(0, 200)}`)
  }

  onStep('done')
  return res.json() as Promise<AnalysisResult>
}

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${BASE}/health`)
    return res.ok
  } catch {
    return false
  }
}

import { useState, useCallback, useRef } from 'react'
import type { AnalysisResult, AnalyseRequest, AgentStep } from '../types'
import { runAnalysis } from '../lib/api'

const STEP_SEQUENCE: AgentStep[] = ['news', 'signal', 'alpha', 'risk', 'trade', 'done']

export function useAnalysis() {
  const [result,   setResult]   = useState<AnalysisResult | null>(null)
  const [step,     setStep]     = useState<AgentStep>('idle')
  const [error,    setError]    = useState<string | null>(null)
  const [loading,  setLoading]  = useState(false)
  const stepRef = useRef(0)

  // Simulate step progression while waiting for the API
  const tickSteps = useCallback(() => {
    stepRef.current = 0
    const delays = [0, 4000, 9000, 14000, 20000]
    delays.forEach((ms, i) => {
      setTimeout(() => {
        if (STEP_SEQUENCE[i]) setStep(STEP_SEQUENCE[i])
      }, ms)
    })
  }, [])

  const analyse = useCallback(async (req: AnalyseRequest) => {
    setLoading(true)
    setError(null)
    setResult(null)
    tickSteps()

    try {
      const data = await runAnalysis(req, () => {})
      setResult(data)
      setStep('done')
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e)
      setError(msg)
      setStep('error')
    } finally {
      setLoading(false)
    }
  }, [tickSteps])

  const reset = useCallback(() => {
    setResult(null)
    setStep('idle')
    setError(null)
    setLoading(false)
  }, [])

  return { result, step, error, loading, analyse, reset }
}

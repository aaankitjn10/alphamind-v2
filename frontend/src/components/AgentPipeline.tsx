import type { AgentStep } from '../types'

const AGENTS: { id: AgentStep; label: string; desc: string }[] = [
  { id: 'news',   label: 'NEWS',   desc: 'Tavily search · macro · FII/DII' },
  { id: 'signal', label: 'SIGNAL', desc: 'Sector scan · stock identification' },
  { id: 'alpha',  label: 'ALPHA',  desc: 'Edge scoring · filtering weak signals' },
  { id: 'risk',   label: 'RISK',   desc: 'yfinance prices · position sizing' },
  { id: 'trade',  label: 'TRADE',  desc: 'Pydantic validation · final output' },
]

const STEP_INDEX: Record<string, number> = {
  idle: -1, news: 0, signal: 1, alpha: 2, risk: 3, trade: 4, done: 5, error: -1,
}

const STATUS_MSG: Record<string, string> = {
  idle:   'Ready — configure and run analysis',
  news:   'NEWS AGENT · Fetching live market news via Tavily search…',
  signal: 'SIGNAL AGENT · Scanning NSE universe for tradable setups…',
  alpha:  'ALPHA AGENT · Scoring signals for genuine edge…',
  risk:   'RISK AGENT · Fetching REAL prices from yfinance · sizing positions…',
  trade:  'TRADE AGENT · Validating trades through Pydantic schema…',
  done:   'Analysis complete — all agents passed',
  error:  'Pipeline encountered an error',
}

interface Props {
  step:  AgentStep
  error: string | null
}

export function AgentPipeline({ step, error }: Props) {
  const currentIdx = STEP_INDEX[step] ?? -1
  const isError    = step === 'error'

  return (
    <div className="pipeline-wrap">
      {/* Status bar */}
      <div className={`status-bar ${isError ? 'status-error' : step === 'done' ? 'status-done' : step !== 'idle' ? 'status-active' : ''}`}>
        <div className={`status-dot ${isError ? 'dot-error' : step === 'done' ? 'dot-done' : step !== 'idle' ? 'dot-active' : ''}`} />
        <span className="status-text">
          {isError ? `Error: ${error}` : STATUS_MSG[step]}
        </span>
        <div className="agent-chips">
          {AGENTS.map((a, i) => (
            <span
              key={a.id}
              className={`agent-chip agent-chip-${a.id} ${i === currentIdx ? 'chip-active' : i < currentIdx ? 'chip-done' : ''}`}
              title={a.desc}
            >
              {a.label}
            </span>
          ))}
        </div>
      </div>

      {/* Progress steps */}
      {step !== 'idle' && (
        <div className="progress-steps">
          {AGENTS.map((a, i) => (
            <div
              key={a.id}
              className={`pstep ${i < currentIdx ? 'pstep-done' : i === currentIdx ? 'pstep-active' : ''}`}
            >
              {String(i + 1).padStart(2, '0')} · {a.label}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

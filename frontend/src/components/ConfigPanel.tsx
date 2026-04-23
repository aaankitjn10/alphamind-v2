import type { AnalyseRequest } from '../types'
import { useState } from 'react'

interface Props {
  onSubmit: (req: AnalyseRequest) => void
  loading:  boolean
}

export function ConfigPanel({ onSubmit, loading }: Props) {
  const [capital,  setCapital]  = useState(500000)
  const [risk,     setRisk]     = useState<AnalyseRequest['risk']>('moderate')
  const [universe, setUniverse] = useState<AnalyseRequest['universe']>('broad')
  const [focus,    setFocus]    = useState<AnalyseRequest['focus']>('all')

  const handle = () => onSubmit({ capital, risk, universe, focus })

  return (
    <section className="config-panel">
      <div className="section-label">Configure Analysis</div>
      <div className="config-row">
        <div className="ctrl-group">
          <label>UNIVERSE</label>
          <select value={universe} onChange={e => setUniverse(e.target.value as AnalyseRequest['universe'])}>
            <option value="broad">Full NSE (Broad Market)</option>
            <option value="nifty50">NIFTY 50</option>
            <option value="nifty200">NIFTY 200</option>
            <option value="midcap">NIFTY Midcap 150</option>
          </select>
        </div>

        <div className="ctrl-group">
          <label>CAPITAL (₹)</label>
          <input
            type="number"
            value={capital}
            min={50000}
            step={50000}
            onChange={e => setCapital(Number(e.target.value))}
          />
        </div>

        <div className="ctrl-group">
          <label>RISK PER TRADE</label>
          <select value={risk} onChange={e => setRisk(e.target.value as AnalyseRequest['risk'])}>
            <option value="conservative">Conservative (1%)</option>
            <option value="moderate">Moderate (2%)</option>
            <option value="aggressive">Aggressive (3%)</option>
          </select>
        </div>

        <div className="ctrl-group">
          <label>SIGNAL FOCUS</label>
          <select value={focus} onChange={e => setFocus(e.target.value as AnalyseRequest['focus'])}>
            <option value="all">All Signals</option>
            <option value="momentum">Momentum</option>
            <option value="value">Value / Earnings</option>
            <option value="event">Event-Driven</option>
          </select>
        </div>

        <button className="run-btn" onClick={handle} disabled={loading}>
          {loading ? '⏳ Analysing…' : '▶ Run Analysis'}
        </button>
      </div>
    </section>
  )
}

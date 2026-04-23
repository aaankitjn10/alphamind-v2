import { useState } from 'react'
import type { Trade, SortKey } from '../types'

interface Props { trades: Trade[] }

const fmt = (n: number) => n.toLocaleString('en-IN', { maximumFractionDigits: 2 })

function ConfBar({ pct }: { pct: number }) {
  const cls = pct >= 75 ? 'conf-hi' : pct >= 60 ? 'conf-mid' : 'conf-lo'
  return (
    <div className="conf-wrap">
      <div className="conf-bar">
        <div className={`conf-fill ${cls}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="conf-pct">{pct}%</span>
    </div>
  )
}

function DetailPanel({ trade }: { trade: Trade }) {
  const up     = trade.upside_pct.toFixed(1)
  const dn     = (((trade.entry - trade.stop_loss) / trade.entry) * 100).toFixed(1)
  const maxGain = fmt((trade.target - trade.entry) * trade.qty)
  const maxLoss = fmt((trade.entry - trade.stop_loss) * trade.qty)

  return (
    <tr className="detail-row">
      <td colSpan={12}>
        <div className="detail-panel">
          <div className="detail-title">◈ {trade.ticker} — {trade.name} · <span className="detail-sector">{trade.sector}</span></div>
          <div className="detail-meta">
            <span><strong>Catalyst:</strong> {trade.catalyst}</span>
            <span><strong>News:</strong> {trade.news_signal}</span>
            <span><strong>Hold:</strong> {trade.holding_period}</span>
          </div>
          <div className="detail-boxes">
            <div className="detail-box detail-box-green">
              <div className="db-label">TARGET</div>
              <div className="db-val green">₹{fmt(trade.target)}</div>
              <div className="db-sub green">+{up}% upside · Max gain ₹{maxGain}</div>
            </div>
            <div className="detail-box detail-box-red">
              <div className="db-label">STOP LOSS</div>
              <div className="db-val red">₹{fmt(trade.stop_loss)}</div>
              <div className="db-sub red">-{dn}% downside · Max loss ₹{maxLoss}</div>
            </div>
            <div className="detail-box detail-box-blue">
              <div className="db-label">POSITION</div>
              <div className="db-val blue">{trade.qty} shares</div>
              <div className="db-sub">₹{fmt(trade.investment)} capital · R/R {trade.rr_ratio.toFixed(2)}x</div>
            </div>
          </div>
        </div>
      </td>
    </tr>
  )
}

export function TradeTable({ trades }: Props) {
  const [sort,      setSort]      = useState<SortKey>('confidence')
  const [sortDir,   setSortDir]   = useState<'desc' | 'asc'>('desc')
  const [expanded,  setExpanded]  = useState<string | null>(null)
  const [filterAction, setFilterAction] = useState<'ALL' | 'BUY' | 'SELL'>('ALL')
  const [filterRisk,   setFilterRisk]   = useState<'ALL' | 'LOW' | 'MEDIUM' | 'HIGH'>('ALL')

  const handleSort = (key: SortKey) => {
    if (sort === key) setSortDir(d => d === 'desc' ? 'asc' : 'desc')
    else { setSort(key); setSortDir('desc') }
  }

  const filtered = trades.filter(t => {
    if (filterAction !== 'ALL' && t.action !== filterAction) return false
    if (filterRisk   !== 'ALL' && t.risk_level !== filterRisk)   return false
    return true
  })

  const sorted = [...filtered].sort((a, b) => {
    const mul = sortDir === 'desc' ? -1 : 1
    if (sort === 'confidence') return mul * (a.confidence - b.confidence)
    if (sort === 'rr_ratio')   return mul * (a.rr_ratio   - b.rr_ratio)
    if (sort === 'upside_pct') return mul * (a.upside_pct - b.upside_pct)
    if (sort === 'action')     return mul * a.action.localeCompare(b.action)
    return 0
  })

  const SortBtn = ({ k, label }: { k: SortKey; label: string }) => (
    <button
      className={`sort-btn ${sort === k ? 'sort-active' : ''}`}
      onClick={() => handleSort(k)}
    >
      {label} {sort === k ? (sortDir === 'desc' ? '↓' : '↑') : ''}
    </button>
  )

  return (
    <section className="trade-section">
      <div className="trade-header">
        <div className="trade-title">
          Trade Recommendations
          <span className="trade-hint"> — click any row to expand · {sorted.length} shown</span>
        </div>
        <div className="trade-controls">
          {/* Filters */}
          <select className="filter-sel" value={filterAction} onChange={e => setFilterAction(e.target.value as typeof filterAction)}>
            <option value="ALL">All Actions</option>
            <option value="BUY">BUY only</option>
            <option value="SELL">SELL only</option>
          </select>
          <select className="filter-sel" value={filterRisk} onChange={e => setFilterRisk(e.target.value as typeof filterRisk)}>
            <option value="ALL">All Risk</option>
            <option value="LOW">Low Risk</option>
            <option value="MEDIUM">Medium Risk</option>
            <option value="HIGH">High Risk</option>
          </select>
          {/* Sort */}
          <SortBtn k="confidence" label="Confidence" />
          <SortBtn k="rr_ratio"   label="R/R"        />
          <SortBtn k="upside_pct" label="Upside"     />
        </div>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>STOCK</th>
              <th>ACTION</th>
              <th>ENTRY ₹</th>
              <th>QTY</th>
              <th>INVEST ₹</th>
              <th>TARGET ₹</th>
              <th>STOP LOSS ₹</th>
              <th>UPSIDE</th>
              <th>R/R</th>
              <th>CONFIDENCE</th>
              <th>RISK</th>
              <th>RATIONALE</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map(t => (
              <>
                <tr
                  key={t.ticker}
                  className={`trade-row ${expanded === t.ticker ? 'row-expanded' : ''}`}
                  onClick={() => setExpanded(expanded === t.ticker ? null : t.ticker)}
                >
                  <td>
                    <div className="ticker">{t.ticker}</div>
                    <div className="ticker-name">{t.name}</div>
                  </td>
                  <td>
                    <span className={`action-badge ${t.action === 'BUY' ? 'badge-buy' : 'badge-sell'}`}>
                      {t.action}
                    </span>
                  </td>
                  <td className="mono">₹{fmt(t.entry)}</td>
                  <td className="mono">{t.qty}</td>
                  <td className="mono">₹{fmt(t.investment)}</td>
                  <td className="mono green">₹{fmt(t.target)}</td>
                  <td className="mono muted">₹{fmt(t.stop_loss)}</td>
                  <td className="mono green">+{t.upside_pct.toFixed(1)}%</td>
                  <td className="mono">{t.rr_ratio.toFixed(1)}x</td>
                  <td><ConfBar pct={t.confidence} /></td>
                  <td>
                    <span className={`risk-badge risk-${t.risk_level.toLowerCase()}`}>
                      {t.risk_level}
                    </span>
                  </td>
                  <td className="rationale">{t.rationale}</td>
                </tr>
                {expanded === t.ticker && <DetailPanel key={`${t.ticker}-detail`} trade={t} />}
              </>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

import type { AnalysisResult } from '../types'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

interface Props { result: AnalysisResult }

export function MarketSummary({ result }: Props) {
  const { sentiment, macro_summary, nifty_view, key_themes, trades, analysis_date } = result

  const buys     = trades.filter(t => t.action === 'BUY').length
  const sells    = trades.length - buys
  const avgConf  = Math.round(trades.reduce((s, t) => s + t.confidence, 0) / trades.length)
  const avgRR    = (trades.reduce((s, t) => s + t.rr_ratio, 0) / trades.length).toFixed(1)
  const totalExp = trades.reduce((s, t) => s + t.investment, 0)

  const sentColor = sentiment === 'BULLISH' ? 'var(--g)' : sentiment === 'BEARISH' ? 'var(--r)' : 'var(--a)'

  // Sector exposure chart data
  const sectorMap: Record<string, number> = {}
  for (const t of trades) {
    const sec = t.sector.split('/')[0].trim()
    sectorMap[sec] = (sectorMap[sec] || 0) + t.investment
  }
  const chartData = Object.entries(sectorMap)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8)
    .map(([name, value]) => ({ name, value: Math.round(value / 1000) }))

  const BAR_COLORS = ['#00d4a0','#4d9fff','#f5a623','#c084fc','#ff4d6d','#5DCAA5','#EF9F27','#85B7EB']

  return (
    <section className="market-summary">
      {/* Summary cards */}
      <div className="summary-grid">
        <div className="sc">
          <div className="sc-label">SENTIMENT</div>
          <div className="sc-val" style={{ color: sentColor }}>{sentiment}</div>
          <div className="sc-sub">{analysis_date}</div>
        </div>
        <div className="sc">
          <div className="sc-label">SIGNALS</div>
          <div className="sc-val blue">{trades.length}</div>
          <div className="sc-sub">{buys} buy · {sells} sell</div>
        </div>
        <div className="sc">
          <div className="sc-label">AVG CONFIDENCE</div>
          <div className="sc-val amber">{avgConf}%</div>
          <div className="sc-sub">Across all trades</div>
        </div>
        <div className="sc">
          <div className="sc-label">AVG R/R</div>
          <div className="sc-val green">{avgRR}x</div>
          <div className="sc-sub">Risk / reward</div>
        </div>
        <div className="sc">
          <div className="sc-label">TOTAL EXPOSURE</div>
          <div className="sc-val">₹{Math.round(totalExp / 1000)}K</div>
          <div className="sc-sub">If all executed</div>
        </div>
      </div>

      {/* Market context + chart */}
      <div className="context-row">
        <div className="market-context">
          <div className="section-label" style={{ marginBottom: 8 }}>Market Intelligence</div>
          <p className="macro-text">{macro_summary}</p>
          <div className="nifty-bar">
            <strong>NIFTY VIEW:</strong> {nifty_view}
          </div>
          <div className="chips">
            {key_themes.map(t => <span key={t} className="chip">{t}</span>)}
          </div>
        </div>

        <div className="sector-chart-wrap">
          <div className="section-label" style={{ marginBottom: 8 }}>Sector Exposure (₹K)</div>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={chartData} layout="vertical" margin={{ left: 0, right: 12 }}>
              <XAxis type="number" tick={{ fontSize: 10, fill: 'var(--di)' }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 10, fill: 'var(--di)' }} width={90} axisLine={false} tickLine={false} />
              <Tooltip
                cursor={{ fill: 'rgba(255,255,255,0.04)' }}
                contentStyle={{ background: 'var(--cd)', border: '1px solid var(--br)', borderRadius: 6, fontSize: 12 }}
                formatter={(v: number) => [`₹${v}K`, 'Exposure']}
              />
              <Bar dataKey="value" radius={[0, 3, 3, 0]}>
                {chartData.map((_, i) => <Cell key={i} fill={BAR_COLORS[i % BAR_COLORS.length]} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </section>
  )
}

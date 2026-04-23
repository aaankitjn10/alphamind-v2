export interface Trade {
  ticker:         string
  name:           string
  sector:         string
  action:         'BUY' | 'SELL'
  entry:          number
  target:         number
  stop_loss:      number
  qty:            number
  investment:     number
  confidence:     number
  risk_level:     'LOW' | 'MEDIUM' | 'HIGH'
  rationale:      string
  catalyst:       string
  news_signal:    string
  holding_period: string
  rr_ratio:       number
  upside_pct:     number
}

export interface AnalysisResult {
  run_id:        string
  analysis_date: string
  sentiment:     'BULLISH' | 'NEUTRAL' | 'BEARISH'
  nifty_view:    string
  macro_summary: string
  key_themes:    string[]
  trades:        Trade[]
  errors:        string[]
}

export interface AnalyseRequest {
  capital:  number
  risk:     'conservative' | 'moderate' | 'aggressive'
  universe: 'broad' | 'nifty50' | 'nifty200' | 'midcap'
  focus:    'all' | 'momentum' | 'value' | 'event'
}

export type SortKey = 'confidence' | 'rr_ratio' | 'upside_pct' | 'action'
export type AgentStep = 'idle' | 'news' | 'signal' | 'alpha' | 'risk' | 'trade' | 'done' | 'error'

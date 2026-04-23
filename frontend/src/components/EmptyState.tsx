export function EmptyState() {
  return (
    <div className="empty-state">
      <div className="empty-icon">◈</div>
      <div className="empty-title">Configure and run to generate NSE trade recommendations.</div>
      <div className="empty-sub">
        5 real agents · Gemini 1.5 Pro · Live prices from yfinance · Pydantic validated
      </div>
      <div className="empty-stack">
        <span className="stack-pill">LangGraph</span>
        <span className="stack-pill">Gemini Pro</span>
        <span className="stack-pill">Tavily Search</span>
        <span className="stack-pill">yfinance</span>
        <span className="stack-pill">FastAPI</span>
      </div>
    </div>
  )
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="error-state">
      <div className="error-icon">⚠</div>
      <div className="error-title">Pipeline Error</div>
      <div className="error-msg">{message}</div>
      <button className="retry-btn" onClick={onRetry}>Retry Analysis</button>
      <div className="error-help">
        Check: backend running at localhost:8000 · API keys in .env · pip install -r requirements.txt
      </div>
    </div>
  )
}

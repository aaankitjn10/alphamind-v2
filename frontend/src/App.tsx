import { Header }        from './components/Header'
import { ConfigPanel }   from './components/ConfigPanel'
import { AgentPipeline } from './components/AgentPipeline'
import { MarketSummary } from './components/MarketSummary'
import { TradeTable }    from './components/TradeTable'
import { EmptyState, ErrorState } from './components/EmptyState'
import { useAnalysis }   from './hooks/useAnalysis'

export default function App() {
  const { result, step, error, loading, analyse, reset } = useAnalysis()

  return (
    <div className="app">
      <Header />
      <main className="main">
        <ConfigPanel onSubmit={analyse} loading={loading} />
        <AgentPipeline step={step} error={error} />

        {result ? (
          <>
            <MarketSummary result={result} />
            <TradeTable trades={result.trades} />
            <div className="disclaimer">
              ⚠ AlphaMind v2 is a decision-support tool, not financial advice.
              Prices fetched live from Yahoo Finance at time of analysis.
              Always verify on your broker before executing. Not SEBI registered.
            </div>
          </>
        ) : error ? (
          <ErrorState message={error} onRetry={reset} />
        ) : (
          <EmptyState />
        )}
      </main>
    </div>
  )
}

import { useEffect, useState } from 'react'

export function Header() {
  const [time, setTime] = useState('')

  useEffect(() => {
    const tick = () => {
      setTime(
        new Intl.DateTimeFormat('en-IN', {
          hour: '2-digit', minute: '2-digit', second: '2-digit',
          hour12: false, timeZone: 'Asia/Kolkata',
        }).format(new Date()) + ' IST'
      )
    }
    tick()
    const id = setInterval(tick, 1000)
    return () => clearInterval(id)
  }, [])

  return (
    <header className="header">
      <div className="logo">
        Alpha<span>Mind</span>
        <span className="logo-sub"> / NSE Intelligence v2</span>
      </div>
      <div className="header-right">
        <div className="badge badge-green">LangGraph · Gemini Pro</div>
        <div className="badge badge-blue">NSE · INDIA</div>
        <span className="clock">{time}</span>
      </div>
    </header>
  )
}

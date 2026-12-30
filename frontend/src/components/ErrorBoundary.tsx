import { Component, type ErrorInfo, type ReactNode } from 'react'
import { AlertTriangle, RotateCcw } from 'lucide-react'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
  message: string
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: '' }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message || 'Unexpected UI error' }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('Spend It Right AI UI error:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-slate-50 p-6">
          <div className="card-surface max-w-md w-full p-6 text-center">
            <div className="w-11 h-11 rounded-2xl bg-rose-100 text-rose-600 flex items-center justify-center mx-auto">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <h1 className="mt-4 text-lg font-bold text-slate-900">Something went wrong</h1>
            <p className="mt-2 text-xs text-slate-600 leading-relaxed">{this.state.message}</p>
            <button
              onClick={() => {
                localStorage.removeItem('sir_active_campaign_id')
                window.location.reload()
              }}
              className="mt-5 inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-indigo-600 text-white text-xs font-semibold"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Reload App
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}

import { useEffect, useRef, useState } from 'react'
import { Bot, Send, Sparkles, User } from 'lucide-react'
import type { ChatMessage } from '../types'

interface Props {
  messages: ChatMessage[]
  onSend: (text: string) => void
  isLoading: boolean
  prefill?: string
  onPrefillConsumed?: () => void
}

const QUICK_COMMANDS = [
  'Reduce my budget to 6 lakhs',
  'Find creators with better engagement',
  'Show me a more affordable campaign',
  'Low risk creators only',
  'Why did you reject this creator?',
  'Compare with a 6 lakh plan',
]

export function CopilotPanel({ messages, onSend, isLoading, prefill, onPrefillConsumed }: Props) {
  const [input, setInput] = useState('')
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (prefill) {
      setInput(prefill)
      onPrefillConsumed?.()
    }
  }, [prefill, onPrefillConsumed])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length])

  const submit = (e?: React.FormEvent) => {
    e?.preventDefault()
    const clean = input.trim()
    if (!clean || isLoading) return
    onSend(clean)
    setInput('')
  }

  return (
    <div className="card-surface flex flex-col h-[560px] lg:h-[calc(100vh-140px)] lg:sticky lg:top-20 overflow-hidden">
      <div className="px-4 py-3.5 border-b border-slate-100 bg-slate-900 text-white flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-indigo-500 flex items-center justify-center">
            <Sparkles className="w-3.5 h-3.5 text-white" />
          </div>
          <div>
            <div className="text-xs font-bold leading-tight">Campaign Copilot</div>
            <div className="text-[10px] text-slate-300">Mutates plan & re-runs ML optimizer</div>
          </div>
        </div>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 overflow-y-auto p-3.5 space-y-3 bg-slate-50/60">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex gap-2 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {m.role === 'assistant' && (
              <div className="w-6 h-6 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center shrink-0 mt-0.5">
                <Bot className="w-3.5 h-3.5" />
              </div>
            )}
            <div
              className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-line ${
                m.role === 'user'
                  ? 'bg-slate-900 text-white rounded-br-sm'
                  : 'bg-white border border-slate-200 text-slate-700 rounded-bl-sm shadow-sm'
              }`}
            >
              {m.text.replace(/\*\*/g, '')}
              {m.actions_taken && m.actions_taken.length > 0 && (
                <div className="mt-2 pt-2 border-t border-slate-100 flex flex-wrap gap-1">
                  {m.actions_taken.map((a, i) => (
                    <span
                      key={i}
                      className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200"
                    >
                      ✓ {a}
                    </span>
                  ))}
                </div>
              )}
            </div>
            {m.role === 'user' && (
              <div className="w-6 h-6 rounded-full bg-slate-200 text-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                <User className="w-3.5 h-3.5" />
              </div>
            )}
          </div>
        ))}
        {isLoading && (
          <div className="text-xs text-indigo-600 font-medium px-2 animate-pulse">
            Recalculating predictions & budget optimization...
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Quick Prompts */}
      <div className="px-3 py-2 border-t border-slate-100 bg-white flex gap-1.5 overflow-x-auto no-print">
        {QUICK_COMMANDS.map((cmd) => (
          <button
            key={cmd}
            type="button"
            disabled={isLoading}
            onClick={() => onSend(cmd)}
            className="shrink-0 text-[10px] font-medium px-2.5 py-1 rounded-full bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 text-slate-700 transition-colors"
          >
            {cmd}
          </button>
        ))}
      </div>

      {/* Input */}
      <form onSubmit={submit} className="p-3 border-t border-slate-200 bg-white flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask or change budget, creators, strategy..."
          disabled={isLoading}
          className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
        <button
          type="submit"
          disabled={isLoading || !input.trim()}
          className="px-3 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white disabled:opacity-50"
          aria-label="Send command"
        >
          <Send className="w-3.5 h-3.5" />
        </button>
      </form>
    </div>
  )
}

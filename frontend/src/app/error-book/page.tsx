'use client'
import React from 'react'
import { useState, useEffect } from 'react'
import { BookOpen, Trash2, ArrowLeft, RefreshCw } from 'lucide-react'

interface ErrorEntry {
  questionId: string; question?: string; correctAnswer?: any; userAnswer?: any
  timestamp: number; wrongCount: number; type?: string
}

export default function ErrorBookPage() {
  const [errors, setErrors] = useState<ErrorEntry[]>([])
  const [selectedError, setSelectedError] = useState<ErrorEntry | null>(null)

  useEffect(() => {
    const data = JSON.parse(localStorage.getItem('error_book') || '[]')
    setErrors(data.sort((a: ErrorEntry, b: ErrorEntry) => b.wrongCount - a.wrongCount))
  }, [])

  const clearAll = () => {
    localStorage.removeItem('error_book')
    setErrors([])
  }

  const removeOne = (id: string) => {
    const updated = errors.filter(e => e.questionId !== id)
    localStorage.setItem('error_book', JSON.stringify(updated))
    setErrors(updated)
  }

  return (
    <main className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8 relative z-10">
      <div className="glass-card rounded-[2xl] p-8 border-cyan-800/30">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <BookOpen className="w-6 h-6 text-red-400" />
            <div>
              <h1 className="text-xl font-semibold text-cyan-100">错题本</h1>
              <p className="text-xs text-gray-500 font-mono mt-0.5">
                {errors.length > 0 ? '共 ' + errors.length + ' 道错题，按错误频率排序' : '暂无错题记录'}
              </p>
            </div>
          </div>
          {errors.length > 0 && (
            <button onClick={clearAll}
              className="px-3 py-1.5 rounded-lg text-xs font-mono border border-red-700/50 text-red-400 hover:bg-red-950/30 transition-colors flex items-center gap-1">
              <Trash2 className="w-3 h-3" /> 清空全部
            </button>
          )}
        </div>

        {errors.length === 0 ? (
          <div className="text-center py-12">
            <div className="text-4xl mb-4 opacity-30">🎉</div>
            <p className="text-gray-500 font-mono text-sm">还没有错题记录！继续加油！</p>
          </div>
        ) : (
          <div className="space-y-2">
            {errors.map((err, idx) => (
              <div key={err.questionId}
                className="p-4 rounded-xl bg-red-950/10 border border-red-900/30 hover:border-red-700/50 transition-colors cursor-pointer"
                onClick={() => setSelectedError(selectedError?.questionId === err.questionId ? null : err)}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="text-lg text-red-400">#{idx + 1}</span>
                    <div>
                      <div className="text-sm text-red-300 font-mono">
                        {err.question || '题目 #' + err.questionId}
                      </div>
                      <div className="text-xs text-gray-500 font-mono mt-0.5">
                        错误 {err.wrongCount} 次 · {new Date(err.timestamp).toLocaleDateString()}
                      </div>
                    </div>
                  </div>
                  <button onClick={(e) => { e.stopPropagation(); removeOne(err.questionId); }}
                    className="text-xs text-gray-500 hover:text-red-400 transition-colors px-2 py-1">
                    ✕
                  </button>
                </div>
                {selectedError?.questionId === err.questionId && err.userAnswer !== undefined && (
                  <div className="mt-3 p-3 rounded-lg bg-cyan-950/30 border border-cyan-900/40">
                    <div className="text-xs text-gray-500 font-mono">你的答案: <span className="text-red-400">{String(err.userAnswer)}</span></div>
                    <div className="text-xs text-gray-500 font-mono mt-1">正确答案: <span className="text-emerald-400">{String(err.correctAnswer)}</span></div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </main>
  )
}
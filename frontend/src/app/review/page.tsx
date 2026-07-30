'use client'
import React from 'react'
import { useState, useEffect, useCallback } from 'react'
import { safeApi } from '@/lib/api'
import { useToast } from '@/hooks/useToast'
import { RotateCw, ThumbsUp, ThumbsDown, Meh, Zap, BookOpen, BarChart3 } from 'lucide-react'

interface ReviewCard {
  card_id: number;
 node_id: number | null;
 front: string;
 back: string
  card_type: string;
 stability: number;
 difficulty: number;
 state: number
  next_review: string;
 due_order: number
}

const RATINGS = [
  { value: 1 as const, label: 'Again', sub: '完全忘了', icon: '🔴', color: 'border-red-500/50 hover:bg-red-950/30 text-red-400' },
  { value: 2 as const, label: 'Hard', sub: '有点印象', icon: '🟡', color: 'border-amber-500/50 hover:bg-amber-950/30 text-amber-400' },
  { value: 3 as const, label: 'Good', sub: '记得清楚', icon: '🟢', color: 'border-emerald-500/50 hover:bg-emerald-950/30 text-emerald-400' },
  { value: 4 as const, label: 'Easy', sub: '太简单了', icon: '🔵', color: 'border-blue-500/50 hover:bg-blue-950/30 text-blue-400' },
]

export default function ReviewPage() {
  const { addToast } = useToast()
  const [cards, setCards] = useState<ReviewCard[]>([])
  const [currentIndex, setCurrentIndex] = useState(0)
  const [flipped, setFlipped] = useState(false)
  const [loading, setLoading] = useState(true)
  const [stats, setStats] = useState({ due_count: 0, total_cards: 0, new_cards: 0, learning_cards: 0, review_cards: 0, estimated_minutes: 0 })
  const [projectId, setProjectId] = useState<number | null>(null)
  const [projects, setProjects] = useState<any[]>([])
  const [submitting, setSubmitting] = useState(false)
  const [completed, setCompleted] = useState(0)

  useEffect(() => {
    safeApi.getProjects().then(setProjects).catch(() => {})
  }, [])

  const loadCards = useCallback(async (pid: number) => {
    setLoading(true)
    try {
      const [cardList, statsData] = await Promise.all([
        safeApi.getDueCards(pid, 50),
        safeApi.getReviewStats(pid),
      ])
      setCards(Array.isArray(cardList) ? cardList : [])
      setStats(statsData || { due_count: 0, total_cards: 0, new_cards: 0, learning_cards: 0, review_cards: 0, estimated_minutes: 0 })
      setCurrentIndex(0)
      setFlipped(false)
      setCompleted(0)
    } catch (err) {
      addToast('⚠️ 加载复习卡片失败', 'error')
    } finally {
      setLoading(false)
    }
  }, [addToast])

  const handleRate = async (rating: 1 | 2 | 3 | 4) => {
    const card = cards[currentIndex]
    if (!card || submitting) return
    setSubmitting(true)
    try {
      await fetch('/api/memories/card/' + card.card_id + '/review', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ rating })
      })
      setCompleted(c => c + 1)
      if (currentIndex < cards.length - 1) {
        setCurrentIndex(i => i + 1)
        setFlipped(false)
      } else {
        addToast('🎉 本轮复习完成！完成了 ' + (completed + 1) + ' 张卡片', 'success')
        if (projectId) loadCards(projectId)
      }
    } catch (err) {
      addToast('⚠️ 提交评分失败', 'error')
    } finally {
      setSubmitting(false)
    }
  }

  const currentCard = cards[currentIndex]

  if (!projectId) {
    return (
      <main className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8 py-8 relative z-10">
        <div className="glass-card rounded-[2xl] p-8 text-center">
          <Zap className="w-12 h-12 text-cyan-400 mx-auto mb-4" />
          <h1 className="text-xl font-semibold text-cyan-100 mb-4 font-mono">间隔复习</h1>
          <p className="text-sm text-gray-400 mb-6 font-mono">选择项目开始复习</p>
          <div className="space-y-2 max-w-sm mx-auto">
            {projects.map(p => (
              <button key={p.id} onClick={() => { setProjectId(p.id);
 loadCards(p.id) }}
                className="w-full px-4 py-3 rounded-lg text-sm font-mono bg-cyan-950/30 border border-cyan-900/40 text-cyan-300 hover:border-cyan-600/50 transition-colors text-left">
                📚 {p.title}
              </button>
            ))}
            {projects.length === 0 && (
              <p className="text-xs text-gray-500 font-mono">暂无项目，请先创建学习路线</p>
            )}
          </div>
        </div>
      </main>
    )
  }

  if (loading) {
    return (
      <main className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8 py-8 relative z-10">
        <div className="glass-card rounded-[2xl] p-8 text-center">
          <div className="w-12 h-12 rounded-full border-2 border-cyan-400/30 flex items-center justify-center mx-auto mb-4 animate-pulse">
            <span className="text-xl">🔄</span>
          </div>
          <p className="text-gray-400 font-mono text-sm">加载复习卡片...</p>
        </div>
      </main>
    )
  }

  return (
    <main className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8 py-8 relative z-10">
      {/* Stats header */}
      <div className="glass-card rounded-[2xl] p-4 mb-6 flex items-center justify-between">
        <div className="flex items-center gap-4 text-xs font-mono text-gray-500">
          <span>📊 待复习 <strong className="text-cyan-400">{stats.due_count}</strong></span>
          <span>已完成 <strong className="text-emerald-400">{completed}</strong></span>
          <span>总计 <strong className="text-gray-300">{cards.length}</strong></span>
        </div>
        <button onClick={() => { setProjectId(null);
 setCards([]) }}
          className="text-xs font-mono text-gray-500 hover:text-cyan-400 transition-colors">
          ← 切换项目
        </button>
      </div>

      {/* Flip card */}
      <div className="glass-card rounded-[2xl] min-h-[320px] p-8 mb-6 cursor-pointer border-2 border-primary/30 hover:border-primary/50 transition-all duration-300"
        onClick={() => setFlipped(!flipped)}
        style={{ perspective: '1000px' }}>
        <div className="text-center" style={{ transform: flipped ? 'rotateY(180deg)' : 'rotateY(0deg)', transition: 'transform 0.5s' }}>
          {!flipped ? (
            <div className="space-y-4">
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-cyan-600 to-blue-600 flex items-center justify-center text-3xl mx-auto mb-4 shadow-lg shadow-cyan-500/30">
                <BookOpen className="w-6 h-6 text-white" />
              </div>
              {currentCard ? (
                <>
                  <p className="text-cyan-100 font-mono text-sm leading-relaxed">{currentCard.front}</p>
                  <p className="text-xs text-gray-500 font-mono mt-4">点击卡片翻转查看答案</p>
                </>
              ) : (
                <p className="text-gray-500 font-mono text-sm">暂无待复习卡片</p>
              )}
            </div>
          ) : (
            <div className="space-y-4" style={{ transform: 'rotateY(180deg)' }}>
              <div className="border-b border-cyan-900/40 pb-3">
                <span className="text-xs text-emerald-400 font-mono">✓ 答案</span>
              </div>
              {currentCard && (
                <p className="text-gray-300 font-mono text-sm leading-relaxed">{currentCard.back}</p>
              )}
              <p className="text-xs text-gray-500 font-mono mt-4">点击卡片翻转回去</p>
            </div>
          )}
        </div>
      </div>

      {/* Rating buttons */}
      {currentCard && flipped && (
        <div className="grid grid-cols-4 gap-3">
          {RATINGS.map(r => (
            <button key={r.value} disabled={submitting}
              onClick={(e) => { e.stopPropagation();
 handleRate(r.value);
 setFlipped(false);
 }}
              className={'px-3 py-4 rounded-xl border text-center transition-all duration-200 ' + r.color + (submitting ? ' opacity-50' : '')}>
              <div className="text-lg mb-1">{r.icon}</div>
              <div className="text-sm font-mono font-semibold">{r.label}</div>
              <div className="text-[10px] font-mono opacity-70 mt-0.5">{r.sub}</div>
            </button>
          ))}
        </div>
      )}

      {/* Progress bar */}
      {cards.length > 0 && (
        <div className="mt-6 progress-terminal h-1.5 bg-cyan-950/50 rounded-full overflow-hidden border border-cyan-900/30">
          <div className="h-full rounded-full transition-all duration-500 ease-out"
            style={{ width: ((completed / cards.length) * 100) + '%', background: 'linear-gradient(90deg, #06b6d4, #3b82f6)' }} />
        </div>
      )}
    </main>
  )
}
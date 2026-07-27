'use client'

import { useState, useEffect } from 'react'
import { reviewApi } from '@/lib/api'
import type { Card, ReviewStats, ReviewResult } from '@/lib/api'

interface ReviewPageProps {}

export default function ReviewPage({}: ReviewPageProps) {
  const [projectId, setProjectId] = useState<number | null>(null)
  const [stats, setStats] = useState<ReviewStats | null>(null)
  const [cards, setCards] = useState<Card[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Load initial data on mount
  useEffect(() => {
    const loadData = async () => {
      try {
        // Try to get project ID from localStorage (set by other pages)
        const saved = localStorage.getItem('le_current_project_id')
        const savedId = saved ? parseInt(saved, 10) : null

        if (savedId) {
          await loadProjectData(savedId)
          setProjectId(savedId)
        } else {
          // In a real app, you might fetch project list first
          // For now show empty state
        }
      } catch (err) {
        console.error('Review page load error:', err)
        setError('Failed to load review data. Please check the server.')
      } finally {
        setLoading(false)
      }
    }

    loadData()
  }, [])

  async function loadProjectData(projectId: number) {
    try {
      // Load both stats and cards simultaneously
      const [resStats, resCards] = await Promise.all([
        reviewApi.getStats(projectId),
        reviewApi.getDueCards(projectId, 50),
      ])

      setStats(resStats)
      setCards(resCards)
      setProjectId(projectId)

      // Save to localStorage for tab switching
      localStorage.setItem('le_current_project_id', projectId.toString())
    } catch (err) {
      console.error(`Failed to load project ${projectId}`, err)
      setError(`Failed to load data for project #${projectId}`)
    }
  }

  async function handleReview(cardId: number, rating: number) {
    try {
      const result = await reviewApi.reviewCard(cardId, rating)

      // Refresh cards after review
      if (projectId) {
        await loadProjectData(projectId)
      }

      // Show feedback (could use toast in production)
      console.log('Review successful:', result)
    } catch (err) {
      console.error('Review failed:', err)
      alert('Review failed. Please try again.')
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        Loading review data...
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-red-50">
        <div className="text-red-600">{error}</div>
      </div>
    )
  }

  if (!projectId || !stats) {
    return (
      <main className="max-w-4xl mx-auto px-4 py-8">
        <div className="bg-white rounded-lg shadow border p-8 text-center">
          <div className="text-6xl mb-4">📭</div>
          <h2 className="text-xl font-semibold text-gray-800 mb-2">No projects found</h2>
          <p className="text-gray-600 mb-6">
            Please create a learning route first from the Learning Path page
          </p>
          <a
            href="#/path-generator"
            className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700 inline-block"
          >
            Go to Learning Path
          </a>
        </div>
      </main>
    )
  }

  return (
    <main className="max-w-5xl mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold" style={{ color: '#4F46E5' }}>
          🔄 Interval Repetition Review
        </h1>
        <div className="text-sm text-gray-500">
          Project #{projectId}
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <StatCard
          title="Due Today"
          value={String(stats.due_count)}
          icon="📅"
          comment={stats.due_count > 0 ? 'Cards to review today' : 'All caught up!'}
        />
        <StatCard
          title="Total Cards"
          value={String(stats.total_cards)}
          icon="📚"
          comment={'All flashcards in this project'}
        />
        <StatCard
          title="New to Review"
          value={String(stats.new_cards)}
          icon="🆕"
          comment={'Cards that haven been reviewed yet'}
        />
      </div>

      {/* Estimated Study Time */}
      {stats.estimated_minutes && stats.estimated_minutes > 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <p className="text-blue-800">
            ⏱️ <strong>Estimated review time:</strong> {stats.estimated_minutes.toFixed(1)} minutes
          </p>
          <p className="text-blue-600 text-sm mt-1">
            Based on {stats.due_count} cards at ~2 minutes each
          </p>
        </div>
      )}

      {/* Empty State */}
      {stats.due_count === 0 && cards.length === 0 && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-8 text-center">
          <div className="text-6xl mb-4">🎉</div>
          <h3 className="text-xl font-semibold text-green-800 mb-2">All caught up!</h3>
          <p className="text-green-600">
            You've completed all your scheduled reviews for today.
            Great job staying on top of your spaced repetition!
          </p>
        </div>
      )}

      {/* Cards List */}
      {cards.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-xl font-semibold text-gray-800 mt-8 mb-4">
            🎴 Review Cards ({cards.length} cards due today)
          </h2>

          {cards.map(card => (
            <ReviewCardKey card={card} key={card.id} onRate={handleReview} />
          ))}
        </div>
      )}
    </main>
  )
}

// ========== Sub-component =========

interface ReviewCardProps {
  card: Card
  onRate: (cardId: number, rating: number) => void
}

function ReviewCardKey({ card, onRate }: ReviewCardProps) {
  const [showAnswer, setShowAnswer] = useState(false)

  // Map rating numbers to emoji and labels
  const ratingOptions = [
    { value: 1, emoji: '😖', label: 'Again (Hard)', color: 'bg-red-500' },
    { value: 2, emoji: '😰', label: 'Hard', color: 'bg-orange-500' },
    { value: 3, emoji: '🙂', label: 'Good', color: 'bg-blue-500' },
    { value: 4, emoji: '😄', label: 'Easy', color: 'bg-green-500' },
  ]

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      {/* Front side (question) */}
      <div className="p-6 bg-gray-50 border-b border-gray-100">
        <h3 className="font-semibold text-gray-800 mb-2">Question / Prompt</h3>
        <p className="text-gray-700 whitespace-pre-line">{card.front}</p>
      </div>

      {/* Answer section (hidden by default) */}
      <div className="p-6">
        <div className="mb-4">
          <button
            onClick={() => setShowAnswer(!showAnswer)}
            className="text-sm text-blue-600 hover:text-blue-700 underline"
          >
            {showAnswer ? 'Hide answer' : 'Show answer'}
          </button>
        </div>

        {showAnswer && (
          <div className="mb-6 p-4 bg-blue-50 rounded border border-blue-100">
            <p className="font-medium text-blue-900 mb-2">Answer / Explanation</p>
            <p className="text-blue-800 whitespace-pre-line">{card.back}</p>
          </div>
        )}

        {/* Rating buttons */}
        <div className="border-t pt-4">
          <p className="text-sm text-gray-600 mb-3">How well did you know this?</p>
          <div className="flex gap-2 flex-wrap">
            {ratingOptions.map(option => (
              <button
                key={option.value}
                onClick={() => onRate(card.id, option.value)}
                className={`px-4 py-2 rounded text-white font-medium transition-all hover:shadow-md ${option.color}`}
              >
                {option.emoji} {option.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

// ========== Stat Card Component =========

interface StatCardProps {
  title: string
  value: string
  icon: string
  comment: string
}

function StatCard({ title, value, icon, comment }: StatCardProps) {
  return (
    <div className="bg-white rounded-lg shadow border border-gray-200 p-6 text-center">
      <div className="text-4xl mb-2">{icon}</div>
      <div className="text-3xl font-bold mb-1" style={{ color: '#4F46E5' }}>{value}</div>
      <div className="text-sm text-gray-600 mb-1">{title}</div>
      <div className="text-xs text-gray-500">{comment}</div>
    </div>
  )
}

'use client'
import React from 'react'

import { useState, useEffect } from 'react'

const TASK_ICONS = {
  learn: '📖',
  study: '📝',
  review: '🔄',
  weak: '🧠',
  practice: '🧪',
  note: '✍️',
}

type TaskItem = { id: number; text: string; icon: string; category: string; completed: boolean }

export default function TodayTasks({ projectId }: { projectId: number }) {
  const [tasks, setTasks] = useState<TaskItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Mock API call - will be replaced with real backend call when ready
    const mockTasks: TaskItem[] = [
      { id: 1, text: '学习新知识点（3节待学）', icon: TASK_ICONS.learn, category: 'learn', completed: false },
      { id: 2, text: '继续学习（2节学习中）', icon: TASK_ICONS.study, category: 'study', completed: true },
      { id: 3, text: '复习卡片（5张到期）', icon: TASK_ICONS.review, category: 'review', completed: false },
      { id: 4, text: '薄弱点专项（1节需加强）', icon: TASK_ICONS.weak, category: 'weak', completed: false },
      { id: 5, text: '完成今日练习题', icon: TASK_ICONS.practice, category: 'practice', completed: false },
      { id: 6, text: '记录学习笔记', icon: TASK_ICONS.note, category: 'note', completed: false },
    ]

    // Simulate network delay
    setTimeout(() => {
      setTasks(mockTasks)
      setLoading(false)
    }, 600)
  }, [projectId])

  if (loading) {
    return (
      <div className="mb-4">
        <h3 className="text-xs text-gray-500 font-mono mb-2 tracking-wider">📋 今日任务</h3>
        <div className="border border-cyan-900/30 rounded-xl p-4 bg-cyan-950/20 backdrop-blur-sm min-h-[120px] flex items-center justify-center">
          <span className="text-xs text-gray-600 font-mono animate-pulse">加载任务列表...</span>
        </div>
      </div>
    )
  }

  if (!tasks.length) return null

  const toggleComplete = (id: number) => {
    setTasks(tasks.map(t => t.id === id ? { ...t, completed: !t.completed } : t))
  }

  const pendingCount = tasks.filter(t => !t.completed).length
  const doneCount = tasks.filter(t => t.completed).length

  return (
    <div className="mb-4">
      <h3 className="text-xs text-gray-400 font-mono mb-2 tracking-wider flex items-center gap-1">
        <span>📋 今日任务</span>
        <span className="text-cyan-400">{doneCount}/{tasks.length} 已完成</span>
      </h3>

      {/* Stats bar */}
      <div className="flex gap-2 mb-3">
        <div className="flex-1 bg-emerald-950/20 border border-emerald-700/30 rounded-lg px-2 py-1.5 text-center">
          <span className="text-xs text-emerald-400 font-mono block">已完成</span>
          <span className="text-xs text-emerald-300 font-mono">{doneCount}</span>
        </div>
        <div className="flex-1 bg-cyan-950/20 border border-cyan-700/30 rounded-lg px-2 py-1.5 text-center">
          <span className="text-xs text-cyan-400 font-mono block">进行中</span>
          <span className="text-xs text-cyan-300 font-mono">{pendingCount}</span>
        </div>
      </div>

      <div className="border border-cyan-900/30 rounded-xl p-3 bg-cyan-950/20 backdrop-blur-sm">
        {tasks.map(task => (
          <label key={task.id} className={`flex items-start gap-2 p-2 rounded-lg transition-all duration-200 cursor-group ${
            task.completed ? 'bg-emerald-950/20 border border-emerald-700/20' : 'hover:bg-cyan-950/40'
          }`}>
            <input
              type="checkbox"
              checked={task.completed}
              onChange={() => toggleComplete(task.id)}
              className={`mt-0.5 w-3.5 h-3.5 rounded border ${task.completed ? 'bg-emerald-500 border-emerald-500' : 'border-cyan-700/50'} focus:ring-cyan-400`}
            />

            <span className={`text-base flex-shrink-0 mt-0.5 ${task.completed ? 'text-emerald-400 line-through opacity-60' : 'text-cyan-200'}`}>
              {task.icon}
            </span>

            <div className="flex-1 min-w-0">
              <p className={`text-xs font-mono truncate ${task.completed ? 'text-emerald-300/70 line-through' : 'text-gray-300'}`}>
                {task.text}
              </p>
              <span className={`text-[10px] px-1.5 py-0.5 rounded ml-1 font-mono ${
                task.completed ? 'bg-emerald-950/30 text-emerald-400' : 'bg-cyan-950/30 text-cyan-400'
              }`}>{task.category}</span>
            </div>

            {task.completed && (
              <span className="text-xs text-emerald-400 ml-1 opacity-0 group-hover:opacity-100 transition-opacity">✓</span>
            )}
          </label>
        ))}
      </div>
    </div>
  )
}

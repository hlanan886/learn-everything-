'use client'
import { useState, useEffect } from 'react'

interface TodayTasksProps {
  projectId: number
}

export default function TodayTasks({ projectId }: TodayTasksProps) {
  const [tasks, setTasks] = useState<string[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Simulated task data - in real app, this would fetch from API
    const mockTasks = [
      '📖 学习新知识点（3节待学）',
      '📝 继续学习（2节学习中）',
      '🔄 复习卡片（5张到期）',
      '🧠 薄弱点专项（1节需加强）',
    ]
    setTasks(mockTasks)
    setLoading(false)
  }, [projectId])

  if (loading || tasks.length === 0) {
    return (
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-gray-700 mb-2">今日任务</h3>
        <div className="p-3 bg-gray-50 rounded border border-gray-200 text-sm text-gray-500">
          加载中...
        </div>
      </div>
    )
  }

  return (
    <div className="mb-4">
      <h3 className="text-sm font-semibold text-gray-700 mb-2">📋 今日任务</h3>
      <div className="bg-gradient-to-br from-green-50 to-blue-50 rounded-lg p-4 border-2 border-green-200">
        <div className="flex items-center justify-between mb-3">
          <span className="font-bold text-green-800">🎯 今日学习目标</span>
          <span className="text-xs bg-green-200 text-green-800 px-2 py-1 rounded">
            {tasks.length} 项待办
          </span>
        </div>
        <ul className="space-y-2">
          {tasks.map((task, idx) => (
            <li
              key={idx}
              className="flex items-start space-x-2 p-2 bg-white rounded-md shadow-sm"
            >
              <span className="text-lg flex-shrink-0">{task.split(' ')[0]}</span>
              <span className="text-sm text-gray-800">{task.substring(3)}</span>
            </li>
          ))}
        </ul>
        <div className="mt-3 pt-3 border-t border-green-200">
          <p className="text-xs text-green-700 italic">
            💡 每日建议：每天学 1-2 节 + 复习到期卡片，循序渐进效果最佳。
          </p>
        </div>
      </div>
    </div>
  )
}
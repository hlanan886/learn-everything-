'use client'
import { useState } from 'react'

interface AddCourseModalProps {
  projectId: number
}

export default function AddCourseModal({ projectId }: AddCourseModalProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [title, setTitle] = useState('')
  const [stage, setStage] = useState<'base' | 'strengthen' | 'sprint'>('base')
  const [code, setCode] = useState('')
  const [difficulty, setDifficulty] = useState(3)
  const [hours, setHours] = useState(2)
  const [desc, setDesc] = useState('')
  const [status, setStatus] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    // In a real implementation, this would POST to /api/nodes or similar
    setStatus(`✅ 已添加课程: ${title}`)
    setTimeout(() => {
      setIsOpen(false)
      setTitle('')
      setDesc('')
      setStatus('')
    }, 2000)
  }

  const handleAIGenerate = async () => {
    // Simulate AI generation - in reality, this would call an API
    setStatus('🤖 AI 正在生成教学内容...')
    try {
      // Simulate delay
      await new Promise(resolve => setTimeout(resolve, 1500))
      setStatus('✅ AI 生成完成！')
    } catch (err) {
      setStatus('❌ 生成失败，请重试')
    }
  }

  return (
    <>
      {/* Toggle button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full mt-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors text-sm font-medium flex items-center justify-center gap-2"
      >
        ➕ 添加课程
      </button>

      {/* Modal */}
      {isOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 z-50 flex items-start justify-start p-4 pt-20">
          <div className="bg-white rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200">
              <h2 className="text-xl font-bold text-gray-800 mb-2">添加新课程</h2>
              <p className="text-sm text-gray-600">
                项目编号: #{projectId} &nbsp;|&nbsp;
                阶段: {stage === 'base' ? '🌱 基础' : stage === 'strengthen' ? '💪 强化' : '🔥 冲刺'}
              </p>
            </div>

            {/* Status display */}
            {status && (
              <div className={`px-6 py-3 ${
                status.startsWith('✅') ? 'bg-green-50' : status.startsWith('❌') ? 'bg-red-50' : 'bg-blue-50'
              } border border-transparent`}>
                <p className="text-sm">{status}</p>
              </div>
            )}

            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              {/* Title */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">课程标题 *</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="如：深度学习原理"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                />
              </div>

              {/* Stage and Code row */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">阶段</label>
                  <select
                    value={stage}
                    onChange={(e) => setStage(e.target.value as any)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="base">🌱 基础</option>
                    <option value="strengthen">💪 强化</option>
                    <option value="sprint">🔥 冲刺</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">编号（可选）</label>
                  <input
                    type="text"
                    value={code}
                    onChange={(e) => setCode(e.target.value)}
                    placeholder="如：1.6"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>

              {/* Difficulty and Hours row */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">难度: {difficulty}</label>
                  <input
                    type="range"
                    value={difficulty}
                    onChange={(e) => setDifficulty(parseInt(e.target.value))}
                    min="1"
                    max="5"
                    className="w-full"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">预估学时: {hours}h</label>
                  <input
                    type="number"
                    value={hours}
                    onChange={(e) => setHours(Math.max(1, parseInt(e.target.value) || 1))}
                    min="1"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>

              {/* Description */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">课程描述</label>
                <textarea
                  value={desc}
                  onChange={(e) => setDesc(e.target.value)}
                  rows={3}
                  placeholder="这个课程要学什么..."
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>

              {/* AI Action Row */}
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={handleAIGenerate}
                  className="flex-1 px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 transition-colors text-sm font-medium flex items-center justify-center gap-2"
                >
                  🤖 AI 生成教学内容
                </button>
              </div>

              {/* Submit Row */}
              <div className="flex gap-2 pt-4 border-t">
                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 text-sm font-medium"
                >
                  取消
                </button>
                <button
                  type="submit"
                  disabled={!title}
                  className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors text-sm font-medium disabled:bg-gray-300"
                >
                  💾 添加课程
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  )
}
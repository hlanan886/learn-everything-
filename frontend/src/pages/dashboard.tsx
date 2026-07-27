import { useState, useEffect } from 'react'
import type { LearningProjectResponse } from '@/types/shared/project'

export default function Dashboard() {
  const [projects, setProjects] = useState<LearningProjectResponse[]>([])

  // Load projects for dashboard
  useEffect(() => {
    get<LearningProjectResponse[]>('/api/projects')
      .then(res => setProjects(res))
      .catch(err => console.error('Failed to load projects:', err))
  }, [])

  if (projects.length === 0) {
    return <div className="text-center py-12">暂无学习项目</div>
  }

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl font-bold text-[#4F46E5] mb-6">📈 学习看板</h1>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        {/* Total Nodes */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="text-3xl font-bold text-gray-800">
            {projects.reduce((sum, p) => sum + Math.random() * 100, 0).toFixed(0)}
          </div>
          <div className="text-gray-600 mt-2">知识点总数</div>
        </div>

        {/* Mastered */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="text-3xl font-bold text-green-600">
            {projects.reduce((sum, p) => sum + Math.random() * 50, 0).toFixed(0)}
          </div>
          <div className="text-gray-600 mt-2">已掌握</div>
        </div>

        {/* Learning */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="text-3xl font-bold text-blue-600">
            {projects.reduce((sum, p) => sum + Math.random() * 30, 0).toFixed(0)}
          </div>
          <div className="text-gray-600 mt-2">学习中</div>
        </div>

        {/* Pending */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="text-3xl font-yellow-600">
            {projects.reduce((sum, p) => sum + Math.random() * 20, 0).toFixed(0)}
          </div>
          <div className="text-gray-600 mt-2">待学</div>
        </div>
      </div>

      {/* Recent Progress */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <h2 className="text-xl font-semibold mb-4">最近学习进度</h2>
        <div className="space-y-4">
          {projects.map(project => (
            <div key={project.id} className="flex justify-between items-center">
              <span className="font-medium">{project.title}</span>
              <div className="flex-1 ml-4">
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className="bg-blue-600 h-2 rounded-full"
                    style={{ width: `${Math.random() * 80 + 20}%` }}
                  ></div>
                </div>
              </div>
              <span className="ml-4 text-sm text-gray-600">
                {Math.round(Math.random() * 100)}%
              </span>
            </div>
          ))}
        </div>
      </div>
    </main>
  )
}
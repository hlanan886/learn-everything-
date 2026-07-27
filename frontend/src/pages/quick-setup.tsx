'use client'
import { useState } from 'react'
import { get, post } from '@/lib/api'
import type { ProjectSummary } from '@/types/shared/project'

export default function QuickSetup() {
  const [projects, setProjects] = useState<ProjectSummary[]>([])
  
  // Load projects on mount
  React.useEffect(() => {
    get<ProjectSummary[]>('/api/projects')
      .then(res => setProjects(res))
      .catch(err => console.error('Failed to load projects:', err))
  }, [])

  if (projects.length === 0) {
    return <div className="max-w-xl mx-auto px-4 py-8">暂无项目，请先在项目列表中添加</div>
  }

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl font-bold text-[#4F46E5] mb-6">🚀 快速设置</h1>
      
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <h2 className="text-xl font-semibold mb-4">选择项目并生成内容</h2>
        
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">项目选择</label>
          <select className="w-full p-2 border border-gray-300 rounded-md">
            {projects.map(project => (
              <option key={project.id} value={project.id}>
                #{project.id} {project.title}
              </option>
            ))}
          </select>
        </div>
        
        <button className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors">
          开始AI教学内容生成
        </button>
      </div>
    </main>
  )
}

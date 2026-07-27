import { useState, useEffect } from 'react'
import { type ProjectSummary } from '@/types/shared/project'
import { get } from '@/lib/api'

export default function PathGenerator() {
  const [projects, setProjects] = useState<ProjectSummary[]>([])

  // Load projects
  useEffect(() => {
    get<ProjectSummary[]>('/api/projects')
      .then(res => setProjects(res))
      .catch(err => console.error('Failed to load projects:', err))
  }, [])

  if (projects.length === 0) {
    return <div className="text-center py-12">暂无项目，请先在项目列表中添加</div>
  }

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl font-bold text-[#4F46E5] mb-6">🎯 学习路线生成器</h1>

      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
        <h2 className="text-lg font-semibold mb-4">选择学习主题</h2>
        <select className="w-full p-3 border border-gray-300 rounded-md">
          {projects.map(project => (
            <option key={project.id} value={project.id}>
              #{project.id} {project.title} ({project.topic})
            </option>
          ))}
        </select>
      </div>

      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
        <h3 className="font-semibold text-blue-900 mb-2">算法说明</h3>
        <p className="text-blue-800 text-sm">
          基于知识图谱的依赖关系和节点内容完整性，自动生成最优学习路径。
          系统会分析前置知识、内容质量和掌握度，推荐最适合的学习顺序。
        </p>
      </div>

      <button className="bg-blue-600 text-white px-6 py-3 rounded-md hover:bg-blue-700 transition-colors">
        🚀 生成学习路线
      </button>
    </main>
  )
}
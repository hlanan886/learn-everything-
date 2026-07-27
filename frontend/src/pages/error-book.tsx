import { useState, useEffect } from 'react'

interface ErrorRecord {
  id: number
  topic: string
  question: string
  date: string
}

export default function ErrorBook() {
  const [errors, setErrors] = useState<ErrorRecord[]>([])
  const [loading, setLoading] = useState(true)

  // Load error records (from database/memory service)
  useEffect(() => {
    // In a real app, this would call the error book API
    // get('/api/error-records')
    //   .then(setErrors)
    //   .finally(() => setLoading(false))

    // Mock data for demo purposes
    setTimeout(() => {
      setErrors([
        { id: 1, topic: '神经网络', question: '反向传播如何计算梯度？', date: '2024-01-15' },
        { id: 2, topic: '优化算法', question: 'Adam vs SGD 的区别是什么？', date: '2024-01-20' },
        { id: 3, topic: '深度学习框架', question: 'PyTorch 和 TensorFlow 的主要区别？', date: '2024-01-25' },
      ])
      setLoading(false)
    }, 300)
  }, [])

  if (loading) {
    return <div className="text-center py-12">加载中...</div>
  }

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl font-bold text-[#4F46E5] mb-6">❌ 错题本</h1>

      {errors.length === 0 ? (
        <div className="text-center py-12 text-gray-600">
          <p>暂无错题记录，继续学习吧！</p>
        </div>
      ) : (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
          <table className="min-w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">#</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">知识点</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">问题描述</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">日期</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {errors.map((error) => (
                <tr key={error.id}>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">{error.id}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{error.topic}</td>
                  <td className="px-6 py-4 whitespace-normal text-sm text-gray-700">{error.question}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{error.date}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  )
}
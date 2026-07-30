'use client'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

export default function StudyDashboard() {
  const router = useRouter()
  useEffect(() => {
    router.replace('/dashboard')
  }, [router])
  return (
    <div className=\"min-h-screen flex items-center justify-center relative z-10\">
      <p className=\"text-gray-400 font-mono\">正在跳转到学习看板...</p>
    </div>
  )
}
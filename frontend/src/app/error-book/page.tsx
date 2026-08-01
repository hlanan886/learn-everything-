'use client'
/** 错题本 — 已合并到「温故测验」页，这里重定向保持兼容 */
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

export default function ErrorBookRedirect() {
  const router = useRouter()
  useEffect(() => {
    router.replace('/quiz-test?tab=errorbook')
  }, [router])
  return (
    <div className="min-h-screen flex items-center justify-center relative z-10">
      <p className="text-gray-400 font-mono">正在跳转到温故测验 → 错题本...</p>
    </div>
  )
}

'use client'
import React from 'react'

import Link from 'next/link'

export default function TestPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-background text-foreground">
      <div className="text-center space-y-4">
        <div className="text-6xl">🧪</div>
        <h1 className="text-3xl font-bold">App Router 测试页</h1>
        <p className="text-lg text-muted/80">Next.js 14 App Router 环境已就绪</p>
        <Link href="/" className="btn-terminal mt-4">
          ← 返回首页
        </Link>
      </div>
    </div>
  )
}

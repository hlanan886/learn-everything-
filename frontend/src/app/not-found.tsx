'use client'
import React from 'react'

import Link from 'next/link'

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-background text-foreground">
      <div className="text-center space-y-6">
        <div className="text-8xl opacity-30">404</div>
        <h1 className="text-3xl font-bold">页面未找到</h1>
        <p className="text-muted/80 font-mono">抱歉，您访问的页面不存在。</p>
        <Link href="/" className="btn-terminal mt-4 px-6 py-2">
          返回首页
        </Link>
      </div>
    </div>
  )
}

// Next.js 14 App Router requires exporting as default with special naming for 404
export const metadata = { title: '页面未找到 - Learn-everything' }

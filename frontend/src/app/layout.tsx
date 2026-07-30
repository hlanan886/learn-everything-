import React from 'react'
import '@/styles/globals.css'
import Tabs from '@/components/Tabs'
import { ToastProvider } from '@/components/ui/toast'
import ErrorBoundaryWrapper from '@/components/ui/error-boundary'

export const metadata = {
  title: 'Learn-everything | 学习引擎',
  description: 'The only true wisdom is in knowing you know nothing.',
}

// Root layout for App Router - this wraps all pages
export default function RootLayout({
  children
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="zh-CN">
      <body className="antialiased text-cyan-100 min-h-screen">
        <ToastProvider>
          <ErrorBoundaryWrapper>
            {/* Tabs navigation — available on all pages */}
            <Tabs />

            {/* Main content area — each page renders its own content here */}
            <main className="min-h-screen">{children}</main>
          </ErrorBoundaryWrapper>
        </ToastProvider>
      </body>
    </html>
  )
}

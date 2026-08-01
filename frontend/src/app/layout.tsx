import React from 'react'
import '@/styles/globals.css'
import Tabs from '@/components/Tabs'
import { ToastProvider } from '@/components/ui/toast'
import ErrorBoundaryWrapper from '@/components/ui/error-boundary'
import { LlmConfigProvider } from '@/lib/llm-config'
import OnboardingWizard from '@/components/onboarding/OnboardingWizard'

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
          <LlmConfigProvider>
            <ErrorBoundaryWrapper>
              {/* Tabs navigation — available on all pages */}
              <Tabs />

              {/* Main content area — each page renders its own content here */}
              <main className="min-h-screen">{children}</main>

              {/* 全屏新手指南（首次进入弹出） */}
              <OnboardingWizard />
            </ErrorBoundaryWrapper>
          </LlmConfigProvider>
        </ToastProvider>
      </body>
    </html>
  )
}

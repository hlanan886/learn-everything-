"use client"
import React, { ReactNode } from "react"

interface ErrorBoundaryProps { children: ReactNode; fallback?: ReactNode }
interface ErrorBoundaryState { hasError: boolean; error: Error | null; timestamp: number | null }

export class ErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props); this.state = { hasError: false, error: null, timestamp: null }
  }
  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error, timestamp: Date.now() }
  }
  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error("ErrorBoundary:", error, errorInfo)
  }
  resetError = () => this.setState({ hasError: false, error: null, timestamp: null })

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback
      return (
        <div className="h-screen flex items-center justify-center p-8 bg-black">
          <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-8 max-w-md text-center">
            <div className="text-6xl mb-4">🚨</div>
            <h2 className="text-lg font-bold text-red-400 mb-2 font-mono">应用出错啦</h2>
            <p className="text-gray-500 text-sm font-mono mb-4">发生了意外错误</p>
            <button onClick={this.resetError} className="glow-button px-6 py-2 rounded-lg text-sm font-mono">重新加载</button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}

export default function ErrorBoundaryWrapper({ children, fallback }: ErrorBoundaryProps) {
  return <ErrorBoundary fallback={fallback}>{children}</ErrorBoundary>
}

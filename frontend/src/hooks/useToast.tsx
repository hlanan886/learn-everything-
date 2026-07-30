/**
 * toast-hook.ts - 轻量级 Toast 通知钩子
 * 非阻塞式提示，替代 alert() 弹窗打断用户
 */

import { useState, useEffect, useCallback } from 'react'

type ToastType = 'success' | 'error' | 'info' | 'warning'

interface ToastConfig {
  id: string
  message: string
  type: ToastType
  duration?: number // ms, Infinity 表示永久
  onClose?: () => void
}

export function useToast() {
  const [toasts, setToasts] = useState<ToastConfig[]>([])

  /**
   * 添加一条 Toast 通知
   * @param message 显示文字
   * @param type 类型 (default: 'info')
   * @param duration 持续时间毫秒 (default: 3000, 设为 0 则永久)
   */
  const addToast = useCallback(
    (message: string, type: ToastType = 'info', duration: number = 3000) => {
      const id = Date.now().toString() + Math.random().toString(36).substr(2, 9)
      const newToast: ToastConfig = {
        id,
        message,
        type,
        duration: duration === 0 ? Infinity : duration,
      }

      setToasts(prev => [...prev, newToast])

      if (duration > 0 && duration !== Infinity) {
        setTimeout(() => {
          setToasts(prev => prev.filter(t => t.id !== id))
        }, duration)
      }
    },
    []
  )

  /**
   * 手动关闭指定 Toast
   */
  const removeToast = useCallback((id: string) => {
    setToasts(prev => prev.filter(t => t.id !== id))
  }, [])

  // Toast 渲染组件
  const ToastComponent = () => {
    if (toasts.length === 0) return null

    return (
      <div
        className="fixed top-4 right-4 z-[5000] space-y-2 p-4"
        style={{ pointerEvents: 'auto' }}
      >
        {toasts.map(toast => (
          <div
            key={toast.id}
            className={`px-4 py-3 rounded border shadow-lg text-sm font-mono transition-all duration-300 ease-out ${
              toast.type === 'success'
                ? 'bg-emerald-950/90 text-emerald-300 border-emerald-700/50'
                : toast.type === 'error'
                  ? 'bg-red-950/90 text-red-300 border-red-700/50'
                  : toast.type === 'warning'
                    ? 'bg-amber-950/90 text-amber-300 border-amber-700/50'
                    : 'bg-cyan-950/90 text-cyan-300 border-cyan-700/50'
            }`}
            style={{
              animation: 'slideInRight 0.3s ease-out',
              maxWidth: '320px',
            }}
          >
            <div className="flex items-start justify-between">
              <span className="flex-1">{toast.message}</span>
              <button
                onClick={() => removeToast(toast.id)}
                className="ml-2 text-white hover:text-emerald-300 focus:outline-none"
                aria-label="关闭通知"
              >
                &times;
              </button>
            </div>
          </div>
        ))}
      </div>
    )
  }

  // Inject CSS animations dynamically
  useEffect(() => {
    if (typeof document === 'undefined') return

    const style = document.createElement('style')
    style.textContent = `
      @keyframes slideInRight {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
      }
      @keyframes slideOutRight {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
      }
    `
    document.head.appendChild(style)

    return () => {
      document.head.removeChild(style)
    }
  }, [])

  return {
    toasts,
    addToast,
    removeToast,
    ToastComponent,
    // 快捷方法
    success: (msg: string, dur?: number) => addToast(msg, 'success', dur),
    error: (msg: string, dur?: number) => addToast(msg, 'error', dur),
    info: (msg: string, dur?: number) => addToast(msg, 'info', dur),
    warning: (msg: string, dur?: number) => addToast(msg, 'warning', dur),
  }
}

// 声明模块扩展以便在文件中使用 import { useToast } from '@/hooks/useToast'
declare global {
  interface Window {
    __toast: ReturnType<typeof useToast>['ToastComponent']
  }
}

"use client"
import React from 'react'
import { useState, useEffect, createContext, useContext, useCallback, ReactNode } from "react"

type ToastVariant = "success" | "error" | "info" | "warning"

interface ToastItem { id: string; message: string; variant: ToastVariant }

const variantStyles: Record<ToastVariant, string> = {
  success: "bg-emerald-500/20 border-emerald-500 text-emerald-400",
  error:   "bg-red-500/20 border-red-500 text-red-400",
  info:    "bg-cyan-500/20 border-cyan-500 text-cyan-400",
  warning: "bg-amber-500/20 border-amber-500 text-amber-400",
}

interface ToastContextType { addToast: (message: string, variant?: ToastVariant, duration?: number) => void }
const ToastContext = createContext<ToastContextType>({ addToast: () => {} })
export const useToast = () => useContext(ToastContext)

export const ToastProvider = ({ children }: { children: ReactNode }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([])
  const addToast = useCallback((message: string, variant: ToastVariant = "info", duration = 4000) => {
    const id = Date.now().toString()
    setToasts(prev => [...prev, { id, message, variant }])
    setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), duration)
  }, [])
  const removeToast = (id: string) => setToasts(prev => prev.filter(t => t.id !== id))

  return (
    <ToastContext.Provider value={{ addToast }}>
      {children}
      <div className="fixed top-4 right-4 z-50 flex flex-col gap-2 pointer-events-none">
        {toasts.map(t => (
          <div key={t.id} onClick={() => removeToast(t.id)}
            className={`pointer-events-auto flex items-center gap-3 px-4 py-3 rounded-lg border backdrop-blur-md shadow-lg animate-slide-up cursor-pointer ${variantStyles[t.variant]}`}>
            <span className="text-sm font-mono">{t.message}</span>
            <button className="ml-2 text-current opacity-60 hover:opacity-100 text-xs">✕</button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

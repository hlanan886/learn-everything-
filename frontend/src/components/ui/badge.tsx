'use client'
import React from 'react'

import { type ReactNode, FC } from 'react'

// Badge variant 类型
type Variant = 'default' | 'secondary' | 'outline' | 'destructive'

interface BadgeProps {
  variant?: Variant
  className?: string
  children: ReactNode
}

export const Badge: FC<BadgeProps> = ({ variant = 'default', className = '', children }) => {
  // 为每个 variant 定义样式
  const variants: Record<Variant, string> = {
    default: 'bg-accent/10 text-accent border border-accent/30',
    secondary: 'bg-secondary/50 text-foreground border border-border/40',
    outline: 'bg-transparent text-muted border border-border/30',
    destructive: 'bg-red-500/10 text-red-400 border border-red-500/30',
  }

  return (
    <span className={`px-2 py-0.5 rounded-[2px] text-xs font-mono ${variants[variant]} ${className}`}>
      {children}
    </span>
  )
}

export default Badge;

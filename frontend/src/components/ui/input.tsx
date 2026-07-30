'use client'
import React from 'react'

import { type InputHTMLAttributes, forwardRef } from 'react'
// 
// 定义组件接口，继承 HTML input 属性并添加额外 props
interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  variant?: 'default' | 'terminal'
  size?: 'sm' | 'md' | 'lg'
}

const Input = forwardRef<HTMLInputElement, InputProps>((props, ref) => {
  const { variant = 'default', size = 'md', className, ...rest } = props

  // Base styles
  let baseClasses = 'w-full px-3 py-2 font-mono text-sm transition-colors focus:outline-none focus:ring-2'
  let variantClasses = ''
  let sizeClasses = ''

  // Variant styles
  if (variant === 'terminal') {
    variantClasses = 'bg-secondary/40 border border-border/40 text-foreground'
  } else {
    variantClasses = 'bg-background border border-border/30 text-foreground focus:border-primary focus:ring-primary/50'
  }

  // Size styles
  if (size === 'sm') {
    sizeClasses = 'h-8 px-2 text-xs'
  } else if (size === 'lg') {
    sizeClasses = 'h-12 px-4 text-base'
  } else {
    sizeClasses = 'h-10 px-3 text-sm'
  }

  return (
    <input
      ref={ref}
      className={`${baseClasses} ${variantClasses} ${sizeClasses} ${className || ''}`}
      {...rest}
    />
  )
})

Input.displayName = 'Input'

export default Input

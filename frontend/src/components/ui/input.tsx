'use client'
import React from 'react'

import { type InputHTMLAttributes, forwardRef } from 'react'
// 
// 定义组件接口，继承 HTML input 属性并添加额外 props
// 注：排除父类的 size（HTML 的 size 是 number），自定义为 sm/md/lg
interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  variant?: 'default' | 'terminal'
  size?: 'sm' | 'md' | 'lg'
}

const Input = forwardRef<HTMLInputElement, InputProps>((props, ref) => {
  const { variant = 'default', size = 'md', className, ...rest } = props

  // Base styles
  let baseClasses = 'w-full px-3 py-2 font-mono text-sm transition-colors focus:outline-none focus:ring-2'
  let variantClasses = ''
  let sizeClasses = ''

  // Variant styles — 提亮底色与边框，保证输入框边界可见（P0-4 明暗对比优化）
  if (variant === 'terminal') {
    variantClasses = 'bg-secondary/60 border border-border/60 text-foreground placeholder:text-muted-foreground'
  } else {
    variantClasses = 'bg-secondary/50 border border-border/60 text-foreground placeholder:text-muted-foreground focus:border-primary focus:ring-primary/70'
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

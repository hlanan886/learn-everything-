"use client"
import React from 'react'

import { FC, ButtonHTMLAttributes } from "react"

// 扩展 variant 类型，增加 outline 和 ghost
type Variant = "primary" | "secondary" | "outline" | "ghost"
// 扩展 size 类型，增加 sm
type Size = "sm" | "md" | "lg"

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  size?: Size
  loading?: boolean
}

export const Button: FC<ButtonProps> = ({
  variant = "primary",
  size = "md",
  loading = false,
  className = "",
  children,
  ...props
}) => {
  const base = "flex items-center justify-center gap-2 font-medium transition-all duration-300 focus:outline-none focus:ring-2 rounded-[2px] text-sm font-mono"

  // Variants — 为每个 variant 定义样式
  const variants: Record<Variant, string> = {
    primary: "bg-gradient-to-r from-primary to-accent text-white hover:shadow-lg hover:shadow-primary/50 hover:-translate-y-0.5",
    secondary: "bg-secondary/50 text-foreground border border-border/40 hover:bg-secondary/70 hover:text-foreground",
    outline: "border-2 border-primary/50 text-primary bg-transparent hover:bg-primary/10 hover:text-primary",
    ghost: "bg-transparent text-muted hover:bg-accent/10 hover:text-accent border border-transparent hover:border-accent/30",
  }

  // Sizes
  const sizes: Record<Size, string> = {
    sm: "h-8 px-2 text-xs",
    md: "h-10 px-4 text-sm",
    lg: "h-12 px-6 text-base",
  }

  return (
    <button
      type="button"
      className={`${base} ${variants[variant]} ${sizes[size]} ${className} ${(props.disabled || loading) ? "opacity-50 cursor-not-allowed" : ""}`}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading && (
        <span className="relative inline-block h-4 w-4">
          <span className="absolute inset-0 border-2 border-current border-t-transparent rounded-full animate-spin"></span>
        </span>
      )}
      {!loading && children}
    </button>
  )
}




export default Button;

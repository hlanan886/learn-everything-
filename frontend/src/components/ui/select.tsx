'use client'
import React from 'react'

import { type ReactNode, useState, useEffect } from 'react'
 // Radix icons are lightweight, or use Lucide

// 如果未安装 radis-icons，可以使用简单的向下箭头字符替代
const ChevronDown = () => <span className="text-xs">▼</span>

interface SelectProps {
  value: string
  onChange?: (val: string) => void
  children: ReactNode
}

const Select = ({ value, onChange, children }: SelectProps) => {
  const [open, setOpen] = useState(false)

  const handleClick = () => setOpen(!open);

  // 处理点击外部关闭
  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (open && !(e.target instanceof HTMLElement)) {
        setOpen(false)
      }
    }
    // 简单实现：实际项目中建议使用 useClickOutside hook
    return () => {}
  }, [open])

  // 解析选项选项（简化版，假设子元素是 select-item 类型的 div/span）
  const options = React.Children.toArray(children).map((child, idx) => {
    if (!React.isValidElement(child)) return null
    const label = child.props.children as string
    const valueChild = child.props.value || label
    return { value: valueChild as string, label }
  }).filter((o): o is { value: string; label: string } => o !== null)

  return (
    <div className="relative">
      <button
        type="button"
        onClick={handleClick}
        className="w-full flex items-center justify-between px-2 py-1.5 bg-secondary/40 border border-border/40 rounded-[2px] text-xs font-mono text-foreground hover:border-primary focus:outline-none focus:ring-1 focus:ring-primary/50"
      >
        <span>{value}</span>
        <span>▼</span>
      </button>

      {open && (
        <div className="absolute left-0 right-0 top-full z-10 mt-1 bg-card/95 border border-primary/30 rounded-[2px] shadow-lg max-h-48 overflow-y-auto">
          {options.map((opt, idx) => (
            <div
              key={idx}
              onClick={() => {
                setOpen(false)
                onChange?.(opt.value)
              }}
              className="w-full text-left px-2 py-1.5 text-xs font-mono cursor-pointer hover:bg-accent/10 hover:text-accent transition-colors"
            >
              {opt.label}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default Select

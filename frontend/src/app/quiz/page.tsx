'use client'
import React from 'react'

import { useState } from 'react'
import Button from '@/components/ui/button'

export default function Quiz() {
  const [score, setScore] = useState(0)
  const [currentQuestion, setCurrentQuestion] = useState(1)
  const totalQuestions = 5

  const handleAnswer = (correct: boolean) => {
    if (correct) setScore(s => s + 1)
    if (currentQuestion < totalQuestions) {
      setCurrentQuestion(q => q + 1)
    } else {
      alert(`测验完成！你的得分：${score}/${totalQuestions}`)
    }
  }

  return (
    <div className="relative z-10 min-h-screen py-8">
      <main className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="glass-card rounded-[2xl] p-8 mb-6">
          <h1 className="text-2xl font-semibold text-foreground mb-2">📝 温故测验</h1>
          <p className="text-sm text-muted font-mono">检验你的学习成果</p>
        </div>

        <div className="glass-card rounded-[2xl] p-8">
          <div className="text-center mb-8">
            <div className="text-6xl mb-4">❓</div>
            <h2 className="text-xl font-medium text-foreground mb-2">第 {currentQuestion} / {totalQuestions} 题</h2>
            <p className="text-muted font-mono">什么是 React Hooks？</p>
          </div>

          <div className="space-y-3 mb-8">
            <button onClick={() => handleAnswer(false)} variant="outline" size="sm" className="w-full justify-start border-accent/30 text-accent hover:bg-accent/10">
              A. 用于处理副作用的函数
            </button>
            <button onClick={() => handleAnswer(true)} variant="outline" size="sm" className="w-full justify-start border-accent/30 text-accent hover:bg-accent/10">
              B. 在函数组件中使用 state 和其他 React 特性的钩子
            </button>
            <button onClick={() => handleAnswer(false)} variant="outline" size="sm" className="w-full justify-start border-accent/30 text-accent hover:bg-accent/10">
              C. 用于优化组件性能的工具
            </button>
            <button onClick={() => handleAnswer(false)} variant="outline" size="sm" className="w-full justify-start border-accent/30 text-accent hover:bg-accent/10">
              D. 用于连接后端 API 的方法
            </button>
          </div>

          {currentQuestion === totalQuestions && (
            <div className="text-center">
              <div className="text-4xl mb-4">{score >= 3 ? '🎉' : '💪'}</div>
              <h3 className="text-lg font-medium text-foreground">测验完成！</h3>
              <p className="text-muted font-mono mt-2">你答对了 {score} / {totalQuestions} 题</p>
              <button type="button" className="mt-6 font-mono" onClick={() => {
                setCurrentQuestion(1)
                setScore(0)
              }}>
                重新测验
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  )
}

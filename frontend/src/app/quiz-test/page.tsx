'use client'
import React from 'react'

import { useState, useEffect } from 'react'
import { Home, Clock, CheckCircle, XCircle, ChevronRight, RefreshCw, BookOpen, AlertCircle } from 'lucide-react'
import Button from '@/components/ui/button'
import Input from '@/components/ui/input'
import { useToast } from '@/hooks/useToast' // 新增：错误通知 hook
import { safeApi, studyApi } from '@/lib/api'
import ReviewPanel from '@/components/workbench/ReviewPanel'
import ErrorBookPanel from '@/components/workbench/ErrorBookPanel'

// ==================== 自定义 Native Select 组件 ====================
const NativeSelect = ({ value, onChange, options }: {
  value: string
  onChange?: (val: string) => void
  options: { label: string; value: string }[]
}) => (
  <select
    value={value}
    onChange={(e) => onChange?.(e.target.value)}
    className="w-full px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-xs font-mono text-foreground focus:outline-none focus:border-primary"
  >
    {options.map(opt => (
      <option key={opt.value} value={opt.value}>{opt.label}</option>
    ))}
  </select>
)

// ==================== Range Slider 组件 ====================
const RangeSlider = ({ min, max, step, value, onChange }: {
  min: number
  max: number
  step: number
  value: number
  onChange: (val: number) => void
}) => (
  <div className="flex items-center gap-3">
    <span className="text-xs text-muted w-12 font-mono">{min}</span>
    <input
      type="range"
      min={min} max={max} step={step} value={value}
      onChange={(e) => onChange(parseInt(e.target.value))}
      className="flex-1 h-2 bg-secondary rounded-[2px] appearance-none cursor-pointer accent-primary focus:outline-none"
    />
    <span className="text-xs text-accent font-mono w-8 text-right">{value}</span>
    <span className="text-xs text-muted w-12 font-mono">{max}</span>
  </div>
)

// ==================== QuestionCard 组件 ====================
const QuestionCard = ({
  question,
  type,
  options,
  correctAnswer,
  userAnswer,
  onAnswerSelect,
  isAnswered,
  feedback,
}: {
  question: string
  type: 'single' | 'multiple' | 'fill' | 'judge'
  options?: { label: string; value: string }[]
  correctAnswer: string | number[]
  userAnswer: string | string[] | null
  onAnswerSelect: (ans: string | string[]) => void
  isAnswered: boolean
  feedback: 'correct' | 'incorrect' | null
}) => {
  const isChecked = (val: string) => {
    if (type === 'single') return userAnswer === val
    if (type === 'multiple') return Array.isArray(userAnswer) && userAnswer.includes(val)
    return false
  }

  const handleMultiSelect = (val: string) => {
    const current: string[] = Array.isArray(userAnswer) ? [...userAnswer] : (userAnswer ? [userAnswer] : [])
    const updated = current.includes(val) ? current.filter(v => v !== val) : [...current, val]
    onAnswerSelect(updated)
  }

  // 填空题输入框
  const [fillInput, setFillInput] = useState('')

  return (
    <div className={`glass-card rounded-[2xl] p-6 transition-all duration-300 ${
      isAnswered ? (feedback === 'correct' ? 'border-emerald-500/30 bg-emerald-950/20' : 'border-red-500/30 bg-red-950/20') : 'border-border/20'
    }`} style={{ animation: 'slideIn 0.4s ease-out' }}>

      {/* Question Header */}
      <div className="flex items-start gap-3 mb-4">
        <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-mono flex-shrink-0 ${
          isAnswered ? (feedback === 'correct' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/50' : 'bg-red-500/20 text-red-400 border border-red-500/50') : 'bg-accent/10 text-accent'
        }`}>
          {isAnswered ? (feedback === 'correct' ? '✓' : '✗') : '?'}
        </div>
        <div className="flex-1">
          <h3 className="text-sm font-medium text-foreground mb-2">{question}</h3>
          {isAnswered && feedback === 'incorrect' && (
            <div className="text-xs font-mono text-amber-400 mt-1">
              💡 正确答案：{type === 'judge' ? (correctAnswer === 'true' ? '正确' : '错误') : type === 'single' ? typeof correctAnswer === 'string' ? correctAnswer : String.fromCharCode(65 + Number(correctAnswer)) : (Array.isArray(correctAnswer) ? correctAnswer.map(i => String.fromCharCode(65 + i)).join(', ') : String.fromCharCode(65 + Number(correctAnswer)))}
            </div>
          )}
        </div>
      </div>

      {/* Options Area */}
      <div className="space-y-2">
        {type === 'single' && options?.map(opt => (
          <label key={opt.value} className={`flex items-center gap-3 p-3 rounded-[2px] cursor-pointer transition-colors duration-200 border ${
            isAnswered ? (String(opt.value) === correctAnswer ? 'bg-emerald-950/30 border-emerald-500/50' : opt.value === (userAnswer || '') ? 'bg-red-950/30 border-red-500/50' : 'border-border/20 hover:bg-primary/5') : 'border-border/20 hover:bg-primary/5'
          }`}>
            <input
              type="radio"
              name={`q-${type}`}
              value={String(opt.value)}
              checked={isChecked(String(opt.value))}
              onChange={() => onAnswerSelect(String(opt.value))}
              disabled={isAnswered}
              className="accent-primary"
            />
            <span className="text-sm font-mono">{opt.label}</span>
          </label>
        ))}

        {type === 'multiple' && options?.map(opt => (
          <label key={opt.value} className={`flex items-start gap-3 p-3 rounded-[2px] cursor-pointer transition-colors duration-200 border ${
            isAnswered ? ((Array.isArray(correctAnswer) && correctAnswer.includes(Number(opt.value))) ? 'bg-emerald-950/30 border-emerald-500/50' : (userAnswer && (userAnswer as string[]).includes(opt.value)) ? 'bg-red-950/30 border-red-500/50' : 'border-border/20 hover:bg-primary/5') : 'border-border/20 hover:bg-primary/5'
          }`}>
            <input
              type="checkbox"
              checked={isChecked(opt.value)}
              onChange={() => handleMultiSelect(opt.value)}
              disabled={isAnswered}
              className="mt-0.5 accent-primary"
            />
            <span className="text-sm font-mono flex-1">{opt.label}</span>
          </label>
        ))}

        {type === 'fill' && (
          <div className="flex gap-3">
            <input
              type="text"
              value={fillInput}
              onChange={(e) => { setFillInput(e.target.value); onAnswerSelect(e.target.value); }}
              placeholder='请输入答案...'
              className={`flex-1 px-4 py-3 bg-secondary/40 border ${isAnswered ? (feedback === 'correct' ? 'border-emerald-500/50 bg-emerald-950/20' : feedback === 'incorrect' ? 'border-red-500/50 bg-red-950/20' : 'border-border/40') : 'border-border/40'} rounded-[2px] text-sm focus:outline-none focus:border-primary font-mono`}
              disabled={isAnswered}
            />
            <button
              onClick={() => {
                if (!isAnswered) onAnswerSelect(fillInput);
              }}
              disabled={isAnswered || !fillInput.trim()}
              className={`px-6 py-3 rounded-[2px] text-xs font-mono tracking-widest uppercase ${
                isAnswered ? 'opacity-50 cursor-not-allowed border border-border/40 text-muted' : fillInput.trim() ? 'bg-primary text-primary-foreground hover:bg-primary/90' : 'border border-border/40 text-muted cursor-not-allowed'
              }`}
            >
              提交
            </button>
          </div>
        )}

        {type === 'judge' && (
          <div className="grid grid-cols-2 gap-3">
            <label className={`p-4 rounded-[2px] cursor-pointer transition-colors duration-200 border ${
              isAnswered ? (correctAnswer === 'true' ? 'bg-emerald-950/30 border-emerald-500/50' : userAnswer === 'true' ? 'bg-red-950/30 border-red-500/50' : 'border-border/20 hover:bg-primary/5') : 'border-border/20 hover:bg-primary/5'
            }`} onClick={() => onAnswerSelect('true')}>
              <div className="flex items-center justify-between">
                <span className="font-mono text-sm">✓ 正确</span>
                <input type="radio" name={`q-judge`} value="true" checked={isChecked('true')} disabled={isAnswered} className="accent-primary" />
              </div>
            </label>
            <label className={`p-4 rounded-[2px] cursor-pointer transition-colors duration-200 border ${
              isAnswered ? (correctAnswer === 'false' ? 'bg-emerald-950/30 border-emerald-500/50' : userAnswer === 'false' ? 'bg-red-950/30 border-red-500/50' : 'border-border/20 hover:bg-primary/5') : 'border-border/20 hover:bg-primary/5'
            }`} onClick={() => onAnswerSelect('false')}>
              <div className="flex items-center justify-between">
                <span className="font-mono text-sm">✗ 错误</span>
                <input type="radio" name={`q-judge`} value="false" checked={isChecked('false')} disabled={isAnswered} className="accent-primary" />
              </div>
            </label>
          </div>
        )}
      </div>
    </div>
  )
}

// ==================== Report Card 组件 ====================
const ReportCard = ({ score, total, timeTaken, questionsCorrect, questionsTotal, onComplete }: {
  score: number
  total: number
  timeTaken: number
  questionsCorrect: number
  questionsTotal: number
  onComplete: () => void
}) => {
  const percentage = Math.round((score / total) * 100)
  const minutes = Math.floor(timeTaken / 60)
  const seconds = timeTaken % 60

  let emoji = '🧐'
  let title = '继续加油'
  let color = 'text-blue-400'
  if (percentage >= 90) { emoji = '🎉'; title = '优秀！'; color = 'text-emerald-400' }
  else if (percentage >= 70) { emoji = '👍'; title = '良好！'; color = 'text-cyan-400' }
  else if (percentage >= 60) { emoji = '💪'; title = '及格！'; color = 'text-yellow-400' }

  return (
    <div className="glass-card rounded-[2xl] p-8 text-center animate-fade-in-up">
      <div className="text-6xl mb-4">{emoji}</div>
      <h2 className="text-2xl font-semibold text-foreground mb-2">{title}</h2>
      <p className="text-sm text-muted font-mono mb-6">你的学习成果已记录</p>

      <div className="grid grid-cols-3 gap-4 mb-6">
        <div>
          <div className={`text-3xl font-bold ${color}`}>{percentage}%</div>
          <div className="text-xs text-muted font-mono mt-1">正确率</div>
        </div>
        <div>
          <div className="text-3xl font-bold text-accent">{questionsCorrect}/{questionsTotal}</div>
          <div className="text-xs text-muted font-mono mt-1">答对题数</div>
        </div>
        <div>
          <div className="text-3xl font-bold text-primary">{minutes}m {seconds}s</div>
          <div className="text-xs text-muted font-mono mt-1">用时</div>
        </div>
      </div>

      <Button variant="primary" size="sm" className="text-sm font-mono tracking-widest" onClick={onComplete}>
        <RefreshCw className="inline w-3 h-3 mr-1 animate-spin" /> 重新测试
      </Button>
    </div>
  )
}

export default function QuizTestPage() {
  const { addToast } = useToast() // 新增 Toast hook
  const [activePanel, setActivePanel] = useState<'review' | 'quiz' | 'errorbook'>('quiz')
  const [config, setConfig] = useState({
    projectId: '' as string,
    questionCount: 10 as number,
    questionType: 'single' as string,
  })

  // 支持 ?tab=review / ?tab=errorbook 直接进入对应面板（旧路由重定向）
  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const tab = params.get('tab')
    if (tab === 'review') setActivePanel('review')
    else if (tab === 'errorbook') setActivePanel('errorbook')
    else if (tab === 'quiz') setActivePanel('quiz')
  }, [])
  const [isGenerating, setIsGenerating] = useState(false)
  const [generatedQuestions, setGeneratedQuestions] = useState<any[]>([])
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0)
  const [answers, setAnswers] = useState<{ questionId: string; answer: any }[]>([])
  const [startTimer, setStartTimer] = useState<number | null>(null)
  const [timer, setTimer] = useState(0)
  const [showReport, setShowReport] = useState(false)

  // 倒计时逻辑
  useEffect(() => {
    if (startTimer !== null) {
      const interval = setInterval(() => {
        setTimer(prev => prev + 1)
      }, 1000)
      return () => clearInterval(interval)
    }
  }, [startTimer])

  const projectOptions = [
    { value: '1', label: '人工智能入门 (AI基础)' },
    { value: '2', label: 'Python编程进阶 (Python开发)' },
    { value: '3', label: 'Web前端开发 (React)' },
  ]

  const typeOptions = [
    { value: 'single', label: '单选题' },
    { value: 'multiple', label: '多选题' },
    { value: 'fill', label: '填空题' },
    { value: 'judge', label: '判断题' },
  ]

  const handleGenerate = async () => {
    if (!config.projectId) {
      addToast('请选择项目ID', 'warning')
      return
    }
    setIsGenerating(true)
    try {
      // 真实后端出题：projectId 作为 node_id（单节点测验）
      const nodeId = parseInt(config.projectId)
      const gen = await studyApi.generateQuiz(nodeId)
      const questions = (gen?.questions || []).map((q: any) => ({
        id: String(q.question_id || q.id || ''),
        question: q.stem || q.question || '',
        type: _mapQType(q.qtype),
        options: _parseOptions(q.options),
        correctAnswer: q.correctAnswer ?? -1, // 后端不含 answer，批改后回显
      }))

      if (!questions.length) {
        // 降级：无题时提示
        addToast('后端未返回题目，请确认该节点已生成内容', 'warning')
        setGeneratedQuestions([])
        return
      }

      setGeneratedQuestions(questions)
      setCurrentQuestionIndex(0)
      setAnswers([])
      setTimer(0)
      setStartTimer(0)
      setShowReport(false)
      addToast(`✅ 已生成 ${questions.length} 道题`, 'success')
    } catch (err) {
      console.error(err)
      addToast('生成测试失败，请确认已配置 API Key 且节点有内容', 'error')
    } finally {
      setIsGenerating(false)
    }
  }

  // 后端 qtype 映射到前端类型
  const _mapQType = (qt: string): 'single' | 'multiple' | 'fill' | 'judge' => {
    if (qt === 'choice') return 'single'
    if (qt === 'multiple') return 'multiple'
    if (qt === 'fill') return 'fill'
    if (qt === 'judge') return 'judge'
    return 'single'
  }

  // 后端 options（JSON 字符串或数组）解析为 {label, value}
  const _parseOptions = (raw: any): { label: string; value: string }[] | undefined => {
    if (!raw) return undefined
    let arr: any[] = raw
    if (typeof raw === 'string') {
      try { arr = JSON.parse(raw) } catch { return undefined }
    }
    if (!Array.isArray(arr)) return undefined
    return arr.map((opt, i) => {
      const label = typeof opt === 'string' ? opt : (opt.label || String.fromCharCode(65 + i))
      return { label, value: String.fromCharCode(65 + i) }
    })
  }

  const handleAnswer = (questionId: string, answer: any) => {
    const newAnswers = answers.filter(a => a.questionId !== questionId)
    newAnswers.push({ questionId, answer })
    setAnswers(newAnswers)

    if (newAnswers.length === generatedQuestions.length) {
      void calculateScore(newAnswers)
    }
  }

  const calculateScore = async (answers: { questionId: string; answer: any }[]) => {  // 提交到后端批改
    // 后端批改需要 question_id + user_answer，用节点 nodeId 提交
    const nodeId = parseInt(config.projectId)
    const payload = {
      answers: answers.map(a => ({ question_id: parseInt(a.questionId), user_answer: String(a.answer ?? '') })),
      time_spent_ms: timer,
    }
    try {
      const result = await safeApi.submitQuizAttempt(nodeId, payload)
      // 记录错题到错题簿（本地 error_book）
      const wrongOnes = generatedQuestions.filter((q: any) => {
        const ans = answers.find(a => a.questionId === q.id)
        return ans && !_isAnswerCorrect(q, ans.answer)
      }).map((q: any) => {
        const ans = answers.find(a => a.questionId === q.id)
        return { questionId: q.id, question: q.question, correctAnswer: q.correctAnswer, userAnswer: ans?.answer }
      })
      if (wrongOnes.length) {
        try {
          const eb = JSON.parse(localStorage.getItem('error_book') || '[]')
          wrongOnes.forEach((w: any) => {
            const e = eb.find((x: any) => x.questionId === w.questionId)
            if (e) { e.wrongCount++; e.timestamp = Date.now() }
            else { eb.push({ ...w, wrongCount: 1, timestamp: Date.now() }) }
          })
          localStorage.setItem('error_book', JSON.stringify(eb))
        } catch (e) { /* ignore */ }
      }

      setStartTimer(null)
      setShowReport(true)
      addToast(`✅ 批改完成：${result.feedback || `答对 ${result.correct_count}/${result.total_questions}`}`, 'success')
    } catch (err) {
      console.error(err)
      addToast('批改失败，请确认后端已启动', 'error')
    }
  }

  // 判断答案是否正确（后端不含 answer，用本地预估；实际以批改结果为准）
  const _isAnswerCorrect = (q: any, ans: any): boolean => {
    if (q.type === 'single') return String(ans) === String(q.correctAnswer)
    if (q.type === 'multiple') {
      const ca = Array.isArray(q.correctAnswer) ? q.correctAnswer : [q.correctAnswer]
      const ua = Array.isArray(ans) ? ans : [ans]
      return ca.every((v: any) => ua.includes(v)) && ua.every((v: any) => ca.includes(v))
    }
    if (q.type === 'judge') return (ans === 'true' && q.correctAnswer === true) || (ans === 'false' && q.correctAnswer === false)
    if (q.type === 'fill') return String(ans).toLowerCase().includes(String(q.correctAnswer).toLowerCase())
    return false
  }

  const handleNextQuestion = () => {
    if (currentQuestionIndex < generatedQuestions.length - 1) {
      setCurrentQuestionIndex(currentQuestionIndex + 1)
    } else {
      calculateScore(answers)
    }
  }

  const handlePrevQuestion = () => {
    if (currentQuestionIndex > 0) {
      setCurrentQuestionIndex(currentQuestionIndex - 1)
    }
  }

  const resetAll = () => {
    setGeneratedQuestions([])
    setAnswers([])
    setCurrentQuestionIndex(0)
    setTimer(0)
    setStartTimer(null)
    setShowReport(false)
    setConfig({ projectId: '', questionCount: 10, questionType: 'single' })
  }

  if (showReport && generatedQuestions.length > 0) {
    const correctCount = answers.filter(a => {
      const q = generatedQuestions.find(q => q.id === a.questionId)
      if (!q) return false
      if (q.type === 'single') return String(a.answer) === String(q.correctAnswer)
      if (q.type === 'judge') return (a.answer === 'true' && q.correctAnswer === true) || (a.answer === 'false' && q.correctAnswer === false)
      return false
    }).length

    return (
      <ReportCard
        score={answers.length}
        total={generatedQuestions.length}
        timeTaken={timer}
        questionsCorrect={correctCount}
        questionsTotal={generatedQuestions.length}
        onComplete={resetAll}
      />
    )
  }

  return (
    <div className="relative z-10 min-h-screen">
      {/* 温故测验三 tab 导航（复习 / 测验 / 错题）P0-5 */}
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 pt-6">
        <div className="flex gap-2 border-b border-border/20 pb-2">
          <button
            onClick={() => setActivePanel('review')}
            className={`tab-terminal flex-1 text-sm font-medium py-2 ${
              activePanel === 'review' ? 'text-accent border-t-2 border-accent' : 'text-muted hover:text-foreground'
            }`}
          >
            🔄 间隔复习
          </button>
          <button
            onClick={() => setActivePanel('quiz')}
            className={`tab-terminal flex-1 text-sm font-medium py-2 ${
              activePanel === 'quiz' ? 'text-accent border-t-2 border-accent' : 'text-muted hover:text-foreground'
            }`}
          >
            📝 查漏测验
          </button>
          <button
            onClick={() => setActivePanel('errorbook')}
            className={`tab-terminal flex-1 text-sm font-medium py-2 ${
              activePanel === 'errorbook' ? 'text-accent border-t-2 border-accent' : 'text-muted hover:text-foreground'
            }`}
          >
            ❌ 错题本
          </button>
        </div>
      </div>

      {activePanel === 'review' && (
        <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <ReviewPanel />
        </main>
      )}

      {activePanel === 'errorbook' && (
        <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <ErrorBookPanel />
        </main>
      )}

      {activePanel === 'quiz' && (
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {!generatedQuestions.length ? (
          <>
            <div className="glass-card rounded-[2xl] p-6 mb-6 border-b border-cyan-900/40">
              <div className="flex items-center gap-3 mb-2">
                <span className="text-2xl">📝</span>
                <div>
                  <h1 className="text-xl font-semibold text-foreground">查漏补缺测试系统</h1>
                  <p className="text-xs text-muted font-mono mt-1">基于项目的专项练习系统 · 智能选题 · 即时反馈</p>
                </div>
              </div>
            </div>

            <section className="glass-card rounded-[2xl] p-6 mb-6">
              <h2 className="text-sm font-semibold text-foreground mb-4 flex items-center gap-2">
                <Home className="w-4 h-4 text-accent" />
                测试配置
              </h2>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="md:col-span-1">
                  <label className="block text-xs font-medium text-muted mb-2 font-mono">项目 ID</label>
                  <Input
                    type="text"
                    placeholder="请输入项目ID或从下方选择"
                    value={config.projectId}
                    onChange={(e) => setConfig({ ...config, projectId: e.target.value })}
                    className="w-full h-10 px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-xs focus:outline-none focus:border-primary"
                  />
                  <div className="mt-2 space-y-1 max-h-32 overflow-y-auto">
                    {projectOptions.map(opt => (
                      <button
                        key={opt.value}
                        onClick={() => setConfig({ ...config, projectId: opt.value })}
                        className={`w-full text-left px-2 py-1.5 rounded-[2px] text-xs font-mono text-sm transition-colors duration-200 ${
                          config.projectId === opt.value
                            ? 'bg-primary/20 text-accent border border-primary/40'
                            : 'bg-secondary/30 text-muted hover:text-foreground hover:border-border/50'
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="md:col-span-1">
                  <label className="block text-xs font-medium text-muted mb-2 font-mono">题目数量</label>
                  <RangeSlider min={5} max={50} step={5} value={config.questionCount} onChange={(v) => setConfig({ ...config, questionCount: v })} />
                  <p className="text-xs text-muted/70 font-mono mt-2">建议每次测试 10-30 题以保持专注</p>
                </div>

                <div className="md:col-span-1">
                  <label className="block text-xs font-medium text-muted mb-2 font-mono">题型</label>
                  <NativeSelect
                    value={config.questionType}
                    onChange={(v) => setConfig({ ...config, questionType: v })}
                    options={typeOptions}
                  />
                </div>
              </div>

              <div className="flex gap-3 mt-6 justify-end">
                <Button variant="outline" size="sm" onClick={() => setConfig({ projectId: '', questionCount: 10, questionType: 'single' })} className="text-xs font-mono">
                  🔄 重置
                </Button>
                <Button variant="primary" size="sm" onClick={handleGenerate} disabled={isGenerating} className="text-xs font-mono">
                  {isGenerating ? '⏳ 生成中...' : '🎯 生成测试'}
                </Button>
              </div>
            </section>

            {generatedQuestions.length === 0 && !isGenerating && (
              <div className="text-center py-12 glass-card rounded-[2xl] border-dashed border-border/20">
                <div className="text-6xl mb-6 opacity-30">📋</div>
                <h3 className="text-lg font-medium text-foreground mb-2">暂无测试题目</h3>
                <p className="text-sm text-muted/70 font-mono mb-6">请先配置测试参数并点击"生成测试"按钮</p>
                <Button variant="primary" size="sm" onClick={handleGenerate} className="text-xs font-mono">
                  🎯 开始生成测试
                </Button>
              </div>
            )}
          </>
        ) : (
          <div className="mb-6">
            <div className="glass-card rounded-[2xl] p-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-lg font-semibold text-foreground">第 {currentQuestionIndex + 1} / {generatedQuestions.length} 题</h2>
                  <p className="text-xs text-muted font-mono mt-1">{projectOptions.find(p => p.value === config.projectId)?.label || '该项目'}专项练习</p>
                </div>
                <div className="flex items-center gap-3">
                  <Clock className="w-4 h-4 text-accent" />
                  <span className="text-xs font-mono text-accent">{Math.floor(timer / 60)}m {timer % 60}s</span>
                </div>
              </div>

              {/* Progress Bar */}
              <div className="progress-terminal h-1 bg-card rounded-[2px] mb-4 overflow-hidden">
                <div className="progress-bar h-full" style={{ width: `${((currentQuestionIndex + 1) / generatedQuestions.length) * 100}%`, background: 'linear-gradient(90deg, #06b6d4, #3b82f6)' }}></div>
              </div>
            </div>

            {/* Question Display */}
            <div className="space-y-4">
              {generatedQuestions.map((q, idx) => (
                <QuestionCard
                  key={q.id}
                  question={q.question}
                  type={q.type}
                  options={q.options}
                  correctAnswer={q.correctAnswer}
                  userAnswer={answers.find(a => a.questionId === q.id)?.answer || null}
                  onAnswerSelect={(ans: string | string[]) => handleAnswer(q.id, ans)}
                  isAnswered={idx <= currentQuestionIndex}
                  feedback={answers.find(a => a.questionId === q.id)?.answer ? (answers.find(a => a.questionId === q.id)?.answer === q.correctAnswer ? 'correct' : 'incorrect') : null}
                />
              ))}
            </div>

            {/* Navigation Controls */}
            <div className="glass-card rounded-[2xl] p-6 mt-6 flex justify-between items-center">
              <button
                onClick={handlePrevQuestion}
                disabled={currentQuestionIndex === 0}
                className={`px-6 py-3 rounded-[2px] text-sm font-mono tracking-widest uppercase flex items-center gap-2 ${
                  currentQuestionIndex === 0
                    ? 'opacity-50 cursor-not-allowed border border-border/40 text-muted'
                    : 'border-accent/30 text-accent hover:bg-accent/10'
                }`}
              >
                ← 上一题
              </button>

              {currentQuestionIndex < generatedQuestions.length - 1 ? (
                <Button variant="primary" size="sm" className="text-sm font-mono tracking-widest" onClick={handleNextQuestion}>
                  下一题 →
                </Button>
              ) : (
                <Button variant="primary" size="sm" className="text-sm font-mono tracking-widest" onClick={() => handleAnswer(generatedQuestions[generatedQuestions.length - 1].id, answers[answers.length - 1]?.answer || '')}>
                  完成测验 ✓
                </Button>
              )}
            </div>
          </div>
        )}
      </main>
      )}
    </div>
  )
}

// Add animations to page styles
const style = `
@keyframes slideIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes fade-in-up {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes progress-flow {
  0% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}

body .progress-bar {
  background: linear-gradient(90deg, #06b6d4, #3b82f6, #06b6d4);
  background-size: 200% 100%;
  animation: progress-flow 2s linear infinite;
}
`

// Inject styles dynamically
if (typeof window !== 'undefined') {
  const head = document.head
  const styleEl = document.createElement('style')
  styleEl.textContent = style
  head.appendChild(styleEl)
}

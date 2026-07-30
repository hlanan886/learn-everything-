'use client'
import React from 'react'

import { useState } from 'react'
import { UploadIcon, FileTextIcon, SearchIcon, XIcon, Trash2Icon, FolderIcon } from 'lucide-react'
import Button from '@/components/ui/button'
import Input from '@/components/ui/input'

export default function ResourceLibrary() {
  const [activeTab, setActiveTab] = useState<'library' | 'search'>('library')
  const [query, setQuery] = useState('')
  const [searchMode, setSearchMode] = useState('all')

  const fileList = [
    { id: 1, name: '机器学习基础.pdf', size: '2.4 MB', date: '2024-01-15', status: 'completed' },
    { id: 2, name: '深度学习论文合集.zip', size: '156 MB', date: '2024-01-10', status: 'processing' },
    { id: 3, name: '数据科学笔记.md', size: '45 KB', date: '2024-01-08', status: 'completed' },
    { id: 4, name: 'Python编程实战.pdf', size: '8.7 MB', date: '2024-01-05', status: 'completed' },
  ]

  return (
    <div className="relative z-10">
      <main className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="glass-card rounded-[2xl] p-6 mb-6 border-b border-cyan-900/40">
          <div className="flex items-center gap-3 mb-4">
            <span className="text-2xl">📚</span>
            <div>
              <h1 className="text-xl font-semibold text-foreground">资料库与 RAG 问答</h1>
              <p className="text-xs text-muted font-mono mt-1">本地文档上传与自然语言检索系统</p>
            </div>
          </div>

          <div className="flex gap-2 border-b border-border/20 pb-2">
            <button
              onClick={() => setActiveTab('library')}
              className={`tab-terminal flex-1 text-sm font-medium py-2 ${
                activeTab === 'library' ? 'text-accent border-t-2 border-accent' : 'text-muted hover:text-foreground'
              }`}
            >
              📁 资料管理
            </button>
            <button
              onClick={() => setActiveTab('search')}
              className={`tab-terminal flex-1 text-sm font-medium py-2 ${
                activeTab === 'search' ? 'text-accent border-t-2 border-accent' : 'text-muted hover:text-foreground'
              }`}
            >
              🔍 RAG 问答
            </button>
          </div>
        </div>

        {activeTab === 'library' && (
          <div className="space-y-6">
            <section className="glass-card rounded-[2xl] p-6">
              <h2 className="text-sm font-semibold text-foreground mb-4 flex items-center gap-2">
                <FolderIcon className="w-4 h-4 text-accent" />
                上传文档
              </h2>
              <div className="border-2 border-border/40 rounded-[2px] p-8 text-center bg-secondary/30 hover:border-primary/50 transition-colors cursor-pointer">
                <UploadIcon className="w-12 h-12 mx-auto mb-4 text-accent animate-pulse" />
                <p className="text-sm font-medium text-foreground mb-2">拖拽文件到此处或点击选择</p>
                <p className="text-xs text-muted font-mono">支持 PDF、DOCX、TXT、MD 等格式</p>
              </div>
            </section>

            {fileList.length > 0 && (
              <section className="glass-card rounded-[2xl] p-6">
                <h2 className="text-sm font-semibold text-foreground mb-4">已入库文档 ({fileList.length})</h2>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-border/40">
                        <th className="py-2 px-2 text-left text-muted font-mono">文件名</th>
                        <th className="py-2 px-2 text-left text-muted font-mono">大小</th>
                        <th className="py-2 px-2 text-left text-muted font-mono">日期</th>
                        <th className="py-2 px-2 text-left text-muted font-mono">状态</th>
                        <th className="py-2 px-2 text-right text-muted font-mono">操作</th>
                      </tr>
                    </thead>
                    <tbody>
                      {fileList.map((file) => (
                        <tr key={file.id} className="border-b border-border/20 hover:bg-primary/5">
                          <td className="py-2 px-2 text-foreground font-mono">
                            <span className="inline-flex items-center gap-1">
                              <FolderIcon className="w-3 h-3" />
                              {file.name}
                            </span>
                          </td>
                          <td className="py-2 px-2 text-muted font-mono">{file.size}</td>
                          <td className="py-2 px-2 text-muted font-mono">{file.date}</td>
                          <td className="py-2 px-2">
                            <span className={`text-xs px-2 py-0.5 rounded-[2px] ${
                              file.status === 'completed' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' :
                              'bg-blue-500/20 text-blue-400 border border-blue-500/30'
                            }`}>
                              {file.status === 'completed' ? '✓ 已处理' : '⏳ 处理中'}
                            </span>
                          </td>
                          <td className="py-2 px-2 text-right">
                            <Button variant="outline" size="sm" className="text-xs border-accent/30 text-accent">
                              详情
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}
          </div>
        )}

        {activeTab === 'search' && (
          <div className="space-y-6">
            <section className="glass-card rounded-[2xl] p-6">
              <h2 className="text-sm font-semibold text-foreground mb-4 flex items-center gap-2">
                <SearchIcon className="w-4 h-4 text-accent" />
                文档检索
              </h2>

              <div className="flex gap-2 mb-4">
                <Button
                  variant={searchMode === 'all' ? 'primary' : 'outline'}
                  size="sm"
                  onClick={() => setSearchMode('all')}
                  className="text-xs font-mono flex-1"
                >
                  🌐 全库搜索
                </Button>
                <Button
                  variant={searchMode === 'file' ? 'primary' : 'outline'}
                  size="sm"
                  onClick={() => setSearchMode('file')}
                  className="text-xs font-mono flex-1"
                >
                  📄 指定文件
                </Button>
              </div>

              <div className="flex gap-2 mb-4">
                <Input
                  type="text"
                  placeholder="输入问题或关键词..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  className="flex-1 h-10 px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] focus:outline-none focus:border-primary text-sm"
                />
                <Button variant="primary" size="sm" className="text-xs font-mono">
                  搜索
                </Button>
              </div>

              {query.trim().length > 0 && (
                <div className="glass-card rounded-[2xl] p-6">
                  <div className="flex justify-between mb-4">
                    <span className="text-xs text-muted font-mono">搜索返回 {Math.floor(Math.random() * 5) + 1} 个结果</span>
                    <button className="text-xs text-accent hover:text-foreground font-mono">全库查看详情</button>
                  </div>

                  {[1, 2, 3].map(i => (
                    <div key={i} className="border-b border-border/20 last:border-b-0 py-4">
                      <div className="flex items-start gap-3">
                        <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-accent font-mono text-xs flex-shrink-0">R{i}</div>
                        <div className="flex-1">
                          <h3 className="text-sm font-medium text-foreground mb-1">{`${query.substring(0, 20)}... 的相关解释`}</h3>
                          <p className="text-xs text-muted/80 leading-relaxed mb-2">
                            这是关于 {query} 的详细解释。AI 助手会从你的文档中提取相关信息，结合上下文提供准确的回答。
                          </p>
                          <div className="flex items-center gap-2 text-xs">
                            <span className="text-accent font-mono">来源：document.pdf</span>
                            <span className="text-border/30">•</span>
                            <span className="text-muted/60 font-mono">置信度: {Math.floor(Math.random() * 20) + 80}%</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {query.trim().length === 0 && (
                <div className="text-center py-12 glass-card rounded-[2xl] border-dashed border-border/20">
                  <div className="text-5xl mb-4 opacity-30">🔎</div>
                  <p className="text-sm text-muted font-mono">输入查询内容开始 RAG 问答</p>
                </div>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  )
}

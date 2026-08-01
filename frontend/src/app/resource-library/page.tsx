'use client'
import React from 'react'

import { useState, useEffect, useCallback, useRef } from 'react'
import { UploadIcon, FileTextIcon, SearchIcon, XIcon, Trash2Icon, FolderIcon } from 'lucide-react'
import Button from '@/components/ui/button'
import Input from '@/components/ui/input'
import { ragApi, RagFileInfo, RagSearchResult } from '@/lib/api'
import { useToast } from '@/hooks/useToast'

export default function ResourceLibrary() {
  const { addToast, ToastComponent } = useToast()
  const [activeTab, setActiveTab] = useState<'library' | 'search'>('library')
  const [query, setQuery] = useState('')
  const [searchMode, setSearchMode] = useState('all')
  const [files, setFiles] = useState<RagFileInfo[]>([])
  const [loadingFiles, setLoadingFiles] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [searching, setSearching] = useState(false)
  const [results, setResults] = useState<RagSearchResult[]>([])
  const [searched, setSearched] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  // 加载真实文件列表
  const loadFiles = useCallback(async () => {
    setLoadingFiles(true)
    try {
      const list = await ragApi.getFiles()
      setFiles(list)
    } catch (e) {
      addToast('加载文件列表失败，请确认后端已启动', 'error')
    } finally {
      setLoadingFiles(false)
    }
  }, [addToast])

  useEffect(() => {
    loadFiles()
  }, [loadFiles])

  // 上传文件（input 选择）
  const handleUpload = async (file: File) => {
    if (!file) return
    setUploading(true)
    try {
      const res = await ragApi.uploadFile(file)
      addToast(res.message || '上传成功', 'success')
      loadFiles()
    } catch (e: any) {
      addToast('上传失败：' + (e?.message || '请确认后端已启动'), 'error')
    } finally {
      setUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) handleUpload(file)
  }

  // 拖拽上传
  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    const file = e.dataTransfer.files?.[0]
    if (file) handleUpload(file)
  }

  // 搜索
  const handleSearch = async () => {
    if (!query.trim()) return
    setSearching(true)
    setSearched(false)
    try {
      const res = await ragApi.search(query, 5)
      setResults(res)
    } catch (e: any) {
      addToast('检索失败：' + (e?.message || '请确认后端已启动'), 'error')
      setResults([])
    } finally {
      setSearching(false)
      setSearched(true)
    }
  }

  return (
    <div className="relative z-10">
      <ToastComponent />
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
              <div
                onDrop={handleDrop}
                onDragOver={(e) => e.preventDefault()}
                onClick={() => fileInputRef.current?.click()}
                className="border-2 border-dashed border-border/40 rounded-[2px] p-8 text-center bg-secondary/30 hover:border-primary/50 transition-colors cursor-pointer"
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,.md,.txt,.html"
                  onChange={handleFileChange}
                  className="hidden"
                />
                <UploadIcon className="w-12 h-12 mx-auto mb-4 text-accent animate-pulse" />
                <p className="text-sm font-medium text-foreground mb-2">
                  {uploading ? '⏳ 上传中...' : '拖拽文件到此处或点击选择'}
                </p>
                <p className="text-xs text-muted font-mono">支持 PDF、DOCX、TXT、MD 等格式（≤15MB）</p>
              </div>
            </section>

            <section className="glass-card rounded-[2xl] p-6">
              <h2 className="text-sm font-semibold text-foreground mb-4">
                已入库文档 ({loadingFiles ? '...' : files.length})
              </h2>
              {files.length === 0 && !loadingFiles ? (
                <div className="text-center py-8 text-muted font-mono text-sm">
                  暂无已上传文档，上传后可在此查看
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-border/40">
                        <th className="py-2 px-2 text-left text-muted font-mono">文件名</th>
                        <th className="py-2 px-2 text-left text-muted font-mono">类型</th>
                        <th className="py-2 px-2 text-left text-muted font-mono">分块数</th>
                        <th className="py-2 px-2 text-left text-muted font-mono">上传时间</th>
                      </tr>
                    </thead>
                    <tbody>
                      {files.map((file, i) => (
                        <tr key={i} className="border-b border-border/20 hover:bg-primary/5">
                          <td className="py-2 px-2 text-foreground font-mono">
                            <span className="inline-flex items-center gap-1">
                              <FileTextIcon className="w-3 h-3" />
                              {file.file_name}
                            </span>
                          </td>
                          <td className="py-2 px-2 text-muted font-mono">{file.file_type || '-'}</td>
                          <td className="py-2 px-2 text-muted font-mono">{file.chunk_count}</td>
                          <td className="py-2 px-2 text-muted font-mono">
                            {file.uploaded_at ? file.uploaded_at.slice(0, 19).replace('T', ' ') : '-'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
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
                <Input
                  type="text"
                  placeholder="输入问题或关键词..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                  className="flex-1 h-10 px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] focus:outline-none focus:border-primary text-sm"
                />
                <Button variant="primary" size="sm" onClick={handleSearch} disabled={searching} className="text-xs font-mono">
                  {searching ? '⏳ 检索中...' : '搜索'}
                </Button>
              </div>

              {searched && results.length === 0 && !searching && (
                <div className="glass-card rounded-[2px] p-6 text-center">
                  <p className="text-sm text-muted font-mono">未找到相关内容，请尝试其他关键词</p>
                </div>
              )}

              {results.length > 0 && (
                <div className="glass-card rounded-[2px] p-6">
                  <div className="flex justify-between mb-4">
                    <span className="text-xs text-muted font-mono">找到 {results.length} 个相关片段</span>
                  </div>
                  {results.map((r, i) => (
                    <div key={i} className="border-b border-border/20 last:border-b-0 py-4">
                      <div className="flex items-start gap-3">
                        <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-accent font-mono text-xs flex-shrink-0">R{i + 1}</div>
                        <div className="flex-1">
                          <div className="text-xs text-cyan-500 font-mono mb-1">
                            来源：{(r.metadata?.file_name || '未知')}
                          </div>
                          <p className="text-xs text-muted/80 leading-relaxed mb-2 whitespace-pre-wrap">
                            {r.highlight || r.page_content.slice(0, 300)}
                          </p>
                          <div className="flex items-center gap-2 text-xs">
                            <span className="text-accent font-mono">相关度: {Math.round(r.relevance_score * 100)}%</span>
                            {r.metadata?.page_number && (
                              <span className="text-muted/60 font-mono">第 {r.metadata.page_number} 页</span>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {!searched && !searching && (
                <div className="text-center py-12 glass-card rounded-[2px] border-dashed border-border/20">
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

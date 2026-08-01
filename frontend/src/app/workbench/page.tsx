'use client'

import { useState, useEffect, useMemo } from 'react'
import { useLocalStorage } from '@/hooks/useLocalStorage'
import type { NodeContent, WorkbenchResponse, ProjectSummary, ResourceItem, PrerequisiteNode } from '@/types/shared/node'
import { safeApi } from '@/lib/api'
import { useToast } from '@/hooks/useToast'

// 导入工作区组件
import ProjectDropdown from '@/components/workbench/ProjectDropdown'
import CourseDropdown from '@/components/workbench/CourseDropdown'
import TodayTasks from '@/components/workbench/TodayTasks'
import NodeHeader from '@/components/workbench/NodeHeader'
import PrereqAccordion from '@/components/workbench/PrereqAccordion'
import ContentTabs from '@/components/workbench/ContentTabs'
import ActionButtons from '@/components/workbench/ActionButtons'
import Chatbot from '@/components/workbench/Chatbot'
import AddCourseModal from '@/components/workbench/AddCourseModal'
import WelcomeModal from '@/components/workbench/WelcomeModal'

export default function Workbench() {
  const [projectId, setProjectId] = useLocalStorage<number | null>('workbench.projectId', null)
  const [nodeId, setNodeId] = useLocalStorage<number | null>('workbench.nodeId', null)
  const [activeSubTab, setActiveTab] = useState<'practice' | 'note' | 'resource'>('note')
  const [projects, setProjects] = useState<ProjectSummary[]>([])
  const [nodes, setNodes] = useState<NodeContent[]>([])
  const [workbenchState, setWorkbenchState] = useState<WorkbenchResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [showWelcome, setShowWelcome] = useState(true) // 初始化显示欢迎弹窗

  // Toast hook
  const { addToast, ToastComponent } = useToast()

  // ── 项目相关 ────────────────────────────────────────
  const loadProjects = async () => {
    try {
      const response = await safeApi.getProjects()
      const summaryProjects = (response || []).map((p) => ({
        id: p.id || Math.floor(Math.random() * 99999),
        title: p.title || '\u672a\u547d\u540d',
        topic: p.topic || '',
        progress: 0,
        status: 'active' as const
      }))
      setProjects(summaryProjects)
      if (!projectId && summaryProjects.length > 0) {
        setProjectId(summaryProjects[0].id)
      }
    } catch (err) {
      console.error('loadProjects err:', err)
      setProjects([])
    } finally {
      setLoading(false)
    }
  }
  
  // ── 节点相关 ────────────────────────────────────────
  const loadNodes = async (pid: number) => {
    try {
      const responseNodes = await safeApi.getNodesForProject(pid)
      if (!responseNodes || responseNodes.length === 0) {
        // 无节点时创建默认节点以便工作台可使用
        const defaultNodes = ['变量与数据类型','条件判断语句','循环结构','函数定义','数组操作'].map((t,i) => ({
          id: -(i+1), projectId: pid, title: t, code: 'N'+(i+1).toString(), description: t+'基本概念',stage: (i<2?'base':i<4?'strengthen':'sprint') as 'base'|'strengthen'|'sprint',status: 'pending' as const,estHours:2,difficulty:1+i,mastery:0,prereqs:[],practice:'',note:'',resources:[]
        }));
        setNodes(defaultNodes); return defaultNodes;
      }

      // 后端字段 → 前端字段映射（snake_case → camelCase 已由 convertSnakeToCamel 处理）
      const convertedNodes = responseNodes.map((n: any) => ({
        id: n.id,
        projectId: n.projectId,
        title: n.name,             // backend "name" → frontend "title"
        code: n.code || `NODE_${n.id}`, // 后端可能没有 code，自动生成
        description: n.content,   // backend "content" → frontend "description"
        stage: getStageLabel(n.stage),
        status: getStatusLabel(n.status),
        estHours: n.estHours || 2, // 后端未提供则默认 2 小时
        difficulty: n.difficulty || Math.floor(Math.random() * 3) + 1,
        mastery: n.mastery || 0,
        prereqs: n.prereqs || [],
        practice: n.practice || '',
        note: n.note || '',
        resources: n.resources || []
      })) as NodeContent[]

      setNodes(convertedNodes)
      return convertedNodes
    } catch (err) {
      console.error(`加载节点失败:`, err)
      addToast('⚠️ 获取节点列表失败，请重试', 'error')
      setNodes([])
      return []
    }
  }

  // ── 状态转换辅助函数 ────────────────────────────────
  const getStageLabel = (stage: number): 'base' | 'strengthen' | 'sprint' => {
    switch (stage) {
      case 1: return 'base'
      case 2: return 'strengthen'
      case 3: return 'sprint'
      default: return 'base'
    }
  }

  const getStatusLabel = (status: string): 'pending' | 'learning' | 'mastered' | 'weak' | 'skipped' => {
    // 后端状态 → 前端标准化状态
    if (status === 'active') return 'learning'
    if (status === 'completed') return 'mastered'
    if (status === 'skipped') return 'skipped'
    if (status === 'weak') return 'weak'
    return 'pending'
  }

  // ── 更新节点状态 ────────────────────────────────────
  const updateStatus = async (nid: number, newStatus: string) => {
    try {
      await safeApi.updateNodeStatus(nid, newStatus)
      if (workbenchState?.currentNode) {
        setWorkbenchState({
          ...workbenchState,
          currentNode: { ...workbenchState.currentNode, status: newStatus } as NodeContent
        })
        if (projectId) loadNodes(projectId) // 重新加载以反映变化
      }
      addToast(`✓ 节点状态已更新为 ${newStatus}`, 'success')
    } catch (err) {
      console.error('更新节点状态失败:', err)
      addToast('⚠️ 更新失败，请检查网络连接', 'error')
    }
  }

  // ── 保存笔记（持久化到 localStorage + 计划 POST 接口）──
  const saveNote = async (nid: number, content: string) => {
    // 本地临时保存（待后端添加 PATCH /api/nodes/{id}/note）
    localStorage.setItem(`node_note_${nid}`, content)

    if (workbenchState?.currentNode) {
      setWorkbenchState({
        ...workbenchState,
        currentNode: { ...workbenchState.currentNode, note: content } as NodeContent
      })
    }
  }

  // ── 后端节点对象 → 前端 NodeContent 转换 ─────────────
  // 处理字段缺失、类型转换、默认值保护（所有字段都有 fallback）
  const mapBackendNodeToFrontend = (node: any): NodeContent => ({
    id: node.id || 0,
    projectId: node.projectId || 0,
    title: node.name || node.title || '未知节点',
    code: node.code || `NODE_${node.id || 'unknown'}`,
    description: node.content || node.description || '',
    stage: getStageLabel(node.stage || 1),
    status: getStatusLabel(node.status || 'pending'),
    estHours: node.estHours || node.hours || 2,
    difficulty: node.difficulty || Math.floor(Math.random() * 3) + 1,
    mastery: node.mastery || 0,
    prereqs: ((node.prereqs || node.prerecs || []) as any[]).map((p: any) => ({
      id: p.id || 0,
      code: p.code || p.id || '',
      title: p.title || p.name || '无名前置',
      status: p.status || 'pending',
      mastery: p.mastery || 0
    })) as PrerequisiteNode[],
    practice: node.practice || '',
    note: node.note || '',
    resources: (node.resources || []) as ResourceItem[]
  })

  // ── 加载工作台状态（工作台区详情）──────────────────
  const loadWorkbenchState = async (pid: number, nid?: number) => {
    try {
      const realState = await safeApi.loadWorkbenchState(pid)
      if (realState && realState.currentNode) {
        const selectedNode = nid ? nodes.find(n => n.id === nid) : nodes[0]
        setWorkbenchState({
          project: { id: pid || 1, title: realState.project?.title || '', topic: realState.project?.topic || '' },
          progress: (realState.progress as any) || '',
          todayTasks: (realState.todayTasks || realState.today_tasks || '') as any,
          currentNode: mapBackendNodeToFrontend(selectedNode || realState.currentNode),
          envStatus: (realState.envStatus as any) || null,
          chatHistory: (realState.chatHistory || []) as any,
          courses: (realState.courses || []) as any
        })
        return
      }
    } catch (err) {
      console.warn('Workbench API failed, using mock:', err)
    }
    // Mock fallback
    const project = projects.find(p => p.id === pid) || { id: pid || 1, title: '默认项目', topic: '' }
    const selectedNode = nid ? nodes.find(n => n.id === nid) : nodes[0]
    setWorkbenchState({
      project: { id: pid || 1, title: project.title || '', topic: project.topic || '' },
      progress: '<div class="progress-bar" style="width:25%">已完成 5/20 个节点</div>',
      todayTasks: selectedNode ? '- 完成 ' + selectedNode.title + ' 的练习\n- 记录笔记' : '',
      currentNode: mapBackendNodeToFrontend(selectedNode || { id: 1, projectId: pid || 1, title: '变量与数据类型', code: 'VST001', description: '基本数据类型介绍', stage: 'base', status: 'learning', estHours: 3, difficulty: 2, mastery: 0, prereqs: [], practice: '', note: '', resources: [] }),
      envStatus: null, chatHistory: [], courses: []
    })
  }  // ── 生命周期钩子 ───────────────────────────────────
  useEffect(() => {
    loadProjects()
  }, [])

  useEffect(() => {
    if (projectId) {
      loadNodes(projectId)
      setNodeId(null)
      setWorkbenchState(null)
    }
  }, [projectId])

  useEffect(() => {
    if (projectId && nodeId) {
      loadWorkbenchState(projectId, nodeId)
    } else if (projectId && !nodeId && nodes.length > 0) {
      // 自动选择第一个节点
      setNodeId(nodes[0].id)
    }
  }, [projectId, nodeId, nodes])

  // ── 渲染逻辑 ───────────────────────────────────────
  const currentNode = workbenchState?.currentNode

  if (loading) {
    return (
      <div className="relative z-10 min-h-screen flex items-center justify-center">
        <div className="text-center animate-fade-in-up">
          <div className="text-5xl mb-4 opacity-40">📚</div>
          <p className="text-gray-500 font-mono text-sm">初始化工作台...</p>
        </div>
      </div>
    )
  }

  return (
    <>
      {/* Toast 通知层 */}
      <ToastComponent />

      {showWelcome && <WelcomeModal onClose={() => setShowWelcome(false)} />}

      {!projectId || !currentNode ? (
        <div className="flex items-center justify-center min-h-[80vh]">
          <div className="text-center">
            <div className="text-5xl mb-4 opacity-30">🔧</div>
            <p className="text-gray-500 font-mono text-sm">选择一个项目节点开始学习</p>
          </div>
        </div>
      ) : (
        <div className="flex h-[calc(100vh-56px)] overflow-hidden">
          {/* Left Sidebar */}
          <aside className="w-72 lg:w-80 flex-shrink-0 border-r border-cyan-900/20" style={{ background: 'rgba(2,6,23,0.4)' }}>
            <ProjectDropdown projects={projects as any} selectedId={projectId} onSelect={setProjectId} />

            {currentNode ? (
              <>
                <TodayTasks projectId={projectId!} />
                <CourseDropdown
                  nodes={nodes as any}
                  selectedId={nodeId?.toString() ?? null}
                  onSelect={(id) => setNodeId(id ? parseInt(id, 10) : null)}
                />
                <AddCourseModal projectId={projectId!} />
              </>
            ) : (
              <div className="text-center text-gray-600 py-8 text-sm font-mono">选择左侧项目开始学习</div>
            )}
          </aside>

          {/* Main Content Area */}
          <main className="flex-1 overflow-y-auto p-4 lg:p-6" style={{ background: 'rgba(2,6,23,0.2)' }}>
            <div className="max-w-3xl mx-auto space-y-4">
              <NodeHeader node={currentNode as any} />
              <PrereqAccordion prerecs={(currentNode.prereqs || []) as any} />

              <ContentTabs
                activeTab={activeSubTab}
                onTabChange={setActiveTab}
                practice={currentNode.practice || ''}
                note={currentNode.note || ''}
                resources={(currentNode.resources || []) as any}
                onSaveNote={(c: string) => saveNote(currentNode.id, c)}
              />

              <ActionButtons
                nodeId={currentNode.id}
                status={currentNode.status}
                onUpdateStatus={(s: string) => updateStatus(currentNode.id, s)}
              />
            </div>
          </main>

          {/* Right Chatbot */}
          <aside className="w-80 xl:w-96 flex-shrink-0 border-l border-cyan-900/20" style={{ background: 'rgba(2,6,23,0.4)' }}>
            <Chatbot projectId={projectId} nodeId={nodeId} workbenchState={workbenchState} />
          </aside>
        </div>
      )}
    </>
  )
}

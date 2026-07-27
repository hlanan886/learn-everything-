'use client'
import { useState, useEffect } from 'react'
import { get, post } from '@/lib/api'
import { useLocalStorage } from '@/hooks/useLocalStorage'
import ProjectDropdown from '@/components/workbench/ProjectDropdown'
import CourseDropdown from '@/components/workbench/CourseDropdown'
import TodayTasks from '@/components/workbench/TodayTasks'
import NodeHeader from '@/components/workbench/NodeHeader'
import PrereqAccordion from '@/components/workbench/PrereqAccordion'
import ContentTabs from '@/components/workbench/ContentTabs'
import ActionButtons from '@/components/workbench/ActionButtons'
import Chatbot from '@/components/workbench/Chatbot'
import AddCourseModal from '@/components/workbench/AddCourseModal'
// Import shared types from backend schemas
import { type NodeContent, type WorkbenchResponse, type ProjectSummary } from '@/types/shared/node'

export default function Workbench() {
  // Persisted state
  const [projectId, setProjectId] = useLocalStorage<number | null>('workbench.projectId', null)
  const [nodeId, setNodeId] = useLocalStorage<number | null>('workbench.nodeId', null)
  const [activeSubTab, setActiveTab] = useState<'practice' | 'note' | 'resource'>('note')

  // State for fetched data
  const [projects, setProjects] = useState<ProjectSummary[]>([])
  const [nodes, setNodes] = useState<NodeContent[]>([])
  const [workbenchState, setWorkbenchState] = useState<WorkbenchResponse | null>(null)
  const [loading, setLoading] = useState(true)

  // Auto-load projects on mount
  useEffect(() => {
    loadProjects()
    if (!projectId) {
      get<ProjectSummary[]>('/api/projects')
        .then(projs => {
          setProjects(projs)
          if (projs.length > 0) {
            setProjectId(projs[0].id)
          }
        })
        .catch(err => console.error('Failed to load projects:', err))
        .finally(() => setLoading(false))
    } else {
      // If projectId exists, load nodes
      loadNodes(projectId)
    }
  }, [projectId, setProjectId])

  // Load projects list
  const loadProjects = async () => {
    try {
      const res = await get<ProjectSummary[]>('/api/projects')
      setProjects(res)
    } catch (err) {
      console.error('Load projects failed:', err)
    }
  }

  // Load nodes for selected project
  const loadNodes = async (pid: number) => {
    try {
      const res = await get<NodeContent[]>(`/api/projects/${pid}/nodes`)
      setNodes(res)
    } catch (err) {
      console.error('Load nodes failed:', err)
    }
  }

  // Load full workbench state for selected project + node
  const loadWorkbenchState = async (pid: number, nid: number) => {
    try {
      const res = await get<WorkbenchResponse>(`/api/workbench/state/${pid}/${nid}`)
      setWorkbenchState(res)
    } catch (err) {
      console.error('Load workbench state failed:', err)
    } finally {
      setLoading(false)
    }
  }

  // Update nodes list when projectId changes
  useEffect(() => {
    if (projectId) {
      loadNodes(projectId)
      // Also reset node selection when project changes
      setNodeId(null)
      setWorkbenchState(null)
    }
  }, [projectId, setNodeId])

  // Load workbench state when nodeId changes
  useEffect(() => {
    if (projectId && nodeId) {
      loadWorkbenchState(projectId, nodeId)
    }
  }, [projectId, nodeId, setProjectId, setNodeId])

  // Mutation: update node status
  const updateStatus = async (nid: number, newStatus: string) => {
    try {
      await post(`/api/nodes/${nid}/status`, { status: newStatus })
      // Refresh current node's status
      if (workbenchState) {
        const updatedNode = { ...workbenchState.current_node, status: newStatus }
        setWorkbenchState({ current_node: updatedNode })
        // Also refresh nodes list
        if (projectId) {
          loadNodes(projectId)
        }
      }
    } catch (err) {
      console.error('Update status failed:', err)
    }
  }

  // Save note
  const saveNote = async (nid: number, content: string) => {
    try {
      await post(`/api/nodes/${nid}/note`, { content })
      // Refresh note content
      if (workbenchState) {
        const updatedNode = { ...workbenchState.current_node, note: content }
        setWorkbenchState({ current_node: updatedNode })
      }
    } catch (err) {
      console.error('Save note failed:', err)
    }
  }

  // Loading states
  if (loading || !projectId) {
    return <div className="flex items-center justify-center h-screen">加载中...</div>
  }

  // Get current node for convenience
  const currentNode = nodeId ? nodes.find(n => n.id === nodeId) : null

  // Three-column layout
  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      {/* Left Column */}
      <aside
        className="w-80 bg-white border-r border-gray-200 p-4 overflow-y-auto flex-shrink-0"
        style={{ maxHeight: 'calc(100vh - 60px)' }}
      >
        {projects.length > 0 && (
          <ProjectDropdown
            projects={projects}
            selectedId={projectId}
            onSelect={setProjectId}
          />
        )}

        {currentNode && (
          <>
            <TodayTasks projectId={projectId} />
            <CourseDropdown
              nodes={nodes}
              selectedId={nodeId?.toString()}
              onSelect={setNodeId}
            />
            <AddCourseModal projectId={projectId} />
          </>
        )}
      </aside>

      {/* Center Column */}
      <main className="flex-1 overflow-y-auto bg-gray-50 p-6">
        {workbenchState?.current_node ? (
          <>
            <NodeHeader node={workbenchState.current_node} />
            <PrereqAccordion prerecs={workbenchState.current_node.prerecs} />

            <ContentTabs
              activeTab={activeSubTab}
              onTabChange={setActiveTab}
              node={workbenchState.current_node}
              practice={workbenchState.current_node.practice}
              note={workbenchState.current_node.note}
              resources={workbenchState.current_node.resources}
              onSaveNote={(content) =>
                saveNote(workbenchState.current_node.id, content)
              }
            />

            <ActionButtons
              nodeId={workbenchState.current_node.id}
              status={workbenchState.current_node.status}
              onUpdateStatus={(s) =>
                updateStatus(workbenchState.current_node.id, s)
              }
              onRegenerate={() =>
                post(`/api/nodes/${workbenchState.current_node.id}/regenerate`)
              }
              onAudit={() =>
                post(`/api/nodes/${workbenchState.current_node.id}/audit`)
              }
              onNext={() => { /* TODO: implement next logic */ }}
              onPrev={() => { /* TODO: implement prev logic */ }}
            />
          </>
        ) : (
          <div className="text-center text-gray-500 py-12">
            请在左侧选择课程开始学习
          </div>
        )}
      </main>

      {/* Right Column */}
      <section
        className="w-96 bg-white border-l border-gray-200 p-4 overflow-y-auto flex-shrink-0"
        style={{ maxHeight: 'calc(100vh - 60px)' }}
      >
        <Chatbot projectId={projectId} nodeId={nodeId} node={workbenchState?.current_node} />
      </section>
    </div>
  )
}
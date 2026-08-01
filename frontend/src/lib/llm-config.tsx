"use client"
/**
 * LLM 配置全局 Store — API Key / 模型 / base_url
 *
 * 需求："一次输入，全局通用，刷新不丢失"
 *  - localStorage 三键持久化（刷新不丢）
 *  - 保存时同步到后端 POST /api/config/llm（后端 AI 调用能真正用上 Key）
 *  - init 时若 localStorage 有配置且本会话未同步过，自动重同步（防后端重启后丢失）
 */

import React, { createContext, useCallback, useContext, useEffect, useState } from "react"
import { post } from "@/lib/api"

// 与后端 config_store / quick-setup 对齐的 localStorage 键
const LS_KEY = "itnix_api_key"
const LS_MODEL = "itnix_model"
const LS_URL = "itnix_base_url"
// sessionStorage 标记：本会话是否已向后端同步过配置
const SS_SYNCED = "llm_config_synced"

export type LlmStatus = "idle" | "configured" | "saving" | "error"

export interface LlmConfigState {
  apiKey: string
  model: string
  baseUrl: string
  embedModel: string
  status: LlmStatus
  error?: string
}

interface LlmConfigContextValue {
  config: LlmConfigState
  isConfigured: boolean
  saveConfig: (cfg: Partial<LlmConfigState>) => Promise<boolean>
  clearConfig: () => Promise<void>
}

const DEFAULT_STATE: LlmConfigState = {
  apiKey: "",
  model: "",
  baseUrl: "",
  embedModel: "",
  status: "idle",
}

const LlmConfigContext = createContext<LlmConfigContextValue>({
  config: DEFAULT_STATE,
  isConfigured: false,
  saveConfig: async () => false,
  clearConfig: async () => {},
})

export const useLlmConfig = () => useContext(LlmConfigContext)

export function LlmConfigProvider({ children }: { children: React.ReactNode }) {
  const [config, setConfig] = useState<LlmConfigState>(DEFAULT_STATE)

  // 读取 localStorage 的工具
  const readLocal = useCallback((): Partial<LlmConfigState> => {
    try {
      return {
        apiKey: localStorage.getItem(LS_KEY) || "",
        model: localStorage.getItem(LS_MODEL) || "",
        baseUrl: localStorage.getItem(LS_URL) || "",
      }
    } catch {
      return {}
    }
  }, [])

  // init：注入 localStorage → 设置状态 → 按需重同步后端
  useEffect(() => {
    const local = readLocal()
    if (local.apiKey) {
      setConfig(prev => ({
        ...prev,
        apiKey: local.apiKey || "",
        model: local.model || "",
        baseUrl: local.baseUrl || "",
        status: "configured",
      }))
      // 若本会话尚未同步过后端，自动重同步（防后端进程重启后 key 丢失）
      try {
        if (!sessionStorage.getItem(SS_SYNCED)) {
          post("/api/config/llm", {
            api_key: local.apiKey,
            base_url: local.baseUrl,
            chat_model: local.model,
          })
            .catch(() => {}) // 失败不阻塞，用户可手动重试
            .finally(() => sessionStorage.setItem(SS_SYNCED, "1"))
        }
      } catch { /* ignore */ }
    }
  }, [readLocal])

  const saveConfig = useCallback(async (cfg: Partial<LlmConfigState>): Promise<boolean> => {
    setConfig(prev => ({ ...prev, ...cfg, status: "saving", error: undefined }))
    // 写 localStorage（保持兼容旧 quick-setup 读取）
    try {
      if (cfg.apiKey !== undefined) localStorage.setItem(LS_KEY, cfg.apiKey)
      if (cfg.model !== undefined) localStorage.setItem(LS_MODEL, cfg.model)
      if (cfg.baseUrl !== undefined) localStorage.setItem(LS_URL, cfg.baseUrl)
    } catch { /* ignore */ }

    // 同步后端
    try {
      await post("/api/config/llm", {
        api_key: cfg.apiKey,
        base_url: cfg.baseUrl,
        chat_model: cfg.model,
        embed_model: cfg.embedModel,
      })
      sessionStorage.setItem(SS_SYNCED, "1")
      setConfig(prev => ({ ...prev, status: "configured" }))
      return true
    } catch (e) {
      // localStorage 已写（刷新不丢），仅同步后端失败可重试
      setConfig(prev => ({
        ...prev,
        status: "error",
        error: e instanceof Error ? e.message : String(e),
      }))
      return false
    }
  }, [])

  const clearConfig = useCallback(async () => {
    // 清前端状态 + localStorage
    try {
      localStorage.removeItem(LS_KEY)
      localStorage.removeItem(LS_MODEL)
      localStorage.removeItem(LS_URL)
      sessionStorage.removeItem(SS_SYNCED)
    } catch { /* ignore */ }
    setConfig(DEFAULT_STATE)
    // 清后端
    try { await post("/api/config/llm/clear", {}) } catch { /* ignore */ }
  }, [])

  const isConfigured = Boolean(config.apiKey)

  return (
    <LlmConfigContext.Provider value={{ config, isConfigured, saveConfig, clearConfig }}>
      {children}
    </LlmConfigContext.Provider>
  )
}

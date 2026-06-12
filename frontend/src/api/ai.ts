import apiClient from './client'
import type { ApiResponse } from '../types'

export interface ProposalData {
  summary: string
  root_cause: string
  short_term_suggestions: string[]
  long_term_suggestions: string[]
}

export interface SimilarCaseData {
  source_id: string
  content: string
  similarity: number
}

export interface RAGProposalData extends ProposalData {
  similar_cases: SimilarCaseData[]
  rag_enhanced: boolean
}

export const aiApi = {
  /**
   * 生成完整提案
   * AI 请求需要更长时间，设置 60 秒超时
   */
  generateProposal: async (data: {
    complaint: string
    category?: string
    city?: string
    emotion_tag?: string
  }): Promise<ApiResponse<ProposalData>> => {
    const response = await apiClient.post('/ai/generate-proposal', data, {
      timeout: 60000, // 60 秒超时
    })
    return response.data
  },

  /**
   * RAG 检索增强生成提案
   * 检索历史相似案例 + LLM 生成，更精准
   * 超时 90 秒（包含 embedding 生成 + 向量检索 + LLM 生成）
   */
  generateRAGProposal: async (data: {
    complaint: string
    category?: string
    city?: string
    emotion_tag?: string
    top_k?: number
  }): Promise<ApiResponse<RAGProposalData>> => {
    const response = await apiClient.post('/ai/generate-rag-proposal', data, {
      timeout: 90000, // 90 秒超时
    })
    return response.data
  },

  /**
   * 生成简单建议
   * AI 请求需要更长时间，设置 60 秒超时
   */
  generateSuggestion: async (data: {
    complaint: string
  }): Promise<ApiResponse<{ suggestion: string }>> => {
    const response = await apiClient.post('/ai/generate-suggestion', data, {
      timeout: 60000, // 60 秒超时
    })
    return response.data
  },
}

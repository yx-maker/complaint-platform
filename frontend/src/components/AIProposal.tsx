import { useState, useCallback } from 'react'
import { useMutation } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { aiApi, type ProposalData, type RAGProposalData } from '../api/ai'

interface AIProposalProps {
  complaint: string
  category?: string
  city?: string
  emotionTag?: string
  onSuggestionSelect?: (suggestion: string) => void
}

// 类型校验：验证提案数据是否有效
function isValidProposalData(data: unknown): data is ProposalData {
  if (!data || typeof data !== 'object') {
    return false
  }
  const d = data as Record<string, unknown>
  return (
    typeof d.summary === 'string' &&
    typeof d.root_cause === 'string' &&
    Array.isArray(d.short_term_suggestions) &&
    Array.isArray(d.long_term_suggestions)
  )
}

// 检查是否为 401 错误
function is401Error(error: unknown): boolean {
  if (!error || typeof error !== 'object') return false
  const err = error as Record<string, unknown>
  const response = err.response as Record<string, unknown> | undefined
  return response?.status === 401
}

export default function AIProposal({
  complaint,
  category,
  city,
  emotionTag,
  onSuggestionSelect,
}: AIProposalProps) {
  const navigate = useNavigate()
  const [proposal, setProposal] = useState<ProposalData | null>(null)
  const [ragProposal, setRagProposal] = useState<RAGProposalData | null>(null)
  const [useRAG, setUseRAG] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [is401, setIs401] = useState(false)

  // 基础 AI 提案
  const generateMutation = useMutation({
    mutationFn: aiApi.generateProposal,
    onSuccess: (response) => {
      setIs401(false)
      setRagProposal(null)

      if (!response || typeof response !== 'object') {
        setErrorMessage('AI 返回数据格式错误')
        setProposal(null)
        return
      }

      const data = response.data
      if (!isValidProposalData(data)) {
        setErrorMessage('AI 返回数据无效')
        setProposal(null)
        return
      }

      setErrorMessage(null)
      setProposal(data)
    },
    onError: (error: unknown) => {
      if (is401Error(error)) {
        setIs401(true)
        setErrorMessage('登录已失效，请重新登录')
        setProposal(null)
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        setTimeout(() => navigate('/login', { replace: true }), 1500)
        return
      }
      setIs401(false)
      const err = error as Error
      setErrorMessage(err?.message || 'AI 生成失败，请稍后重试')
      setProposal(null)
    },
  })

  // RAG 增强提案
  const ragMutation = useMutation({
    mutationFn: aiApi.generateRAGProposal,
    onSuccess: (response) => {
      setIs401(false)
      setProposal(null)

      if (!response || typeof response !== 'object') {
        setErrorMessage('RAG AI 返回数据格式错误')
        setRagProposal(null)
        return
      }

      const data = response.data
      if (!isValidProposalData(data)) {
        setErrorMessage('RAG AI 返回数据无效')
        setRagProposal(null)
        return
      }

      setErrorMessage(null)
      setRagProposal(data as RAGProposalData)
    },
    onError: (error: unknown) => {
      if (is401Error(error)) {
        setIs401(true)
        setErrorMessage('登录已失效，请重新登录')
        setRagProposal(null)
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        setTimeout(() => navigate('/login', { replace: true }), 1500)
        return
      }
      setIs401(false)
      const err = error as Error
      setErrorMessage(err?.message || 'RAG AI 生成失败，请稍后重试')
      setRagProposal(null)
    },
  })

  const handleGenerate = useCallback(() => {
    if (complaint.length < 10) return

    const token = localStorage.getItem('access_token')
    if (!token) {
      setIs401(true)
      setErrorMessage('请先登录后再使用 AI 帮写功能')
      setTimeout(() => navigate('/login', { replace: true }), 1500)
      return
    }

    setErrorMessage(null)
    setProposal(null)
    setRagProposal(null)
    setIs401(false)

    if (useRAG) {
      ragMutation.mutate({
        complaint,
        category,
        city,
        emotion_tag: emotionTag,
      })
    } else {
      generateMutation.mutate({
        complaint,
        category,
        city,
        emotion_tag: emotionTag,
      })
    }
  }, [complaint, category, city, emotionTag, useRAG, generateMutation, ragMutation, navigate])

  const handleSuggestionClick = useCallback((suggestion: string) => {
    if (onSuggestionSelect && typeof suggestion === 'string') {
      onSuggestionSelect(suggestion)
    }
  }, [onSuggestionSelect])

  const isPending = generateMutation.isPending || ragMutation.isPending
  const isError = generateMutation.isError || ragMutation.isError
  const isDisabled = complaint.length < 10 || isPending
  const currentProposal = ragProposal || proposal

  return (
    <div className="card p-4">
      {/* 标题栏 */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <span className="text-primary-500" aria-hidden="true">✨</span>
          <h3 className="font-medium">AI 提案生成</h3>
        </div>
        <button
          type="button"
          onClick={handleGenerate}
          disabled={isDisabled}
          className="btn-primary text-sm flex items-center gap-1.5"
        >
          {isPending ? (
            <>
              <span className="inline-block animate-spin" aria-hidden="true">⏳</span>
              <span>生成中...</span>
            </>
          ) : (
            <>
              <span aria-hidden="true">✨</span>
              <span>{useRAG ? 'RAG 增强生成' : '生成提案'}</span>
            </>
          )}
        </button>
      </div>

      {/* RAG 模式切换 */}
      <div className="flex items-center gap-3 mb-4 p-3 bg-gray-50 dark:bg-gray-800/50 rounded-lg">
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            checked={useRAG}
            onChange={(e) => setUseRAG(e.target.checked)}
            className="w-4 h-4 text-primary-500 rounded focus:ring-primary-500"
          />
          <span className="text-sm text-gray-700 dark:text-gray-300">
            🔍 RAG 检索增强
          </span>
        </label>
        {useRAG && (
          <span className="text-xs text-gray-500 dark:text-gray-400">
            检索历史相似案例辅助生成，更精准
          </span>
        )}
      </div>

      {/* 401 错误提示 */}
      {is401 && (
        <div className="p-4 bg-yellow-50 dark:bg-yellow-900/30 border border-yellow-200 dark:border-yellow-800 rounded-lg mb-4">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-yellow-600 dark:text-yellow-400">⚠️</span>
            <span className="font-medium text-yellow-700 dark:text-yellow-300">
              登录已失效
            </span>
          </div>
          <p className="text-sm text-yellow-600 dark:text-yellow-400">
            {errorMessage || '请重新登录后再使用 AI 帮写功能'}
          </p>
          <p className="text-xs text-yellow-500 dark:text-yellow-500 mt-2">
            即将跳转到登录页面...
          </p>
        </div>
      )}

      {/* 其他错误提示 */}
      {!is401 && (isError || errorMessage) && (
        <div className="p-3 bg-red-50 dark:bg-red-900/30 text-red-600 dark:text-red-400 rounded-lg text-sm mb-4">
          <span>{errorMessage || 'AI 生成失败，请稍后重试'}</span>
        </div>
      )}

      {/* 加载中状态 */}
      {isPending && (
        <div className="text-center py-8">
          <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto mb-4"></div>
          <p className="text-sm text-gray-500">
            {useRAG ? '正在检索相似案例并生成建议...' : 'AI 正在分析问题并生成建议...'}
          </p>
        </div>
      )}

      {/* RAG 相似案例展示 */}
      {!isPending && ragProposal?.similar_cases && ragProposal.similar_cases.length > 0 && (
        <div className="mb-4 p-3 bg-indigo-50 dark:bg-indigo-900/20 rounded-lg">
          <h4 className="text-sm font-medium text-indigo-700 dark:text-indigo-300 mb-2">
            🔍 检索到的相似案例
          </h4>
          <div className="space-y-2">
            {ragProposal.similar_cases.map((c, i) => (
              <div key={c.source_id} className="text-xs text-gray-600 dark:text-gray-400">
                <span className="font-medium">案例{i + 1}</span>
                <span className="ml-2 text-indigo-500">相似度 {(c.similarity * 100).toFixed(0)}%</span>
                <p className="mt-0.5 line-clamp-2">{c.content.slice(0, 150)}...</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 提案内容 */}
      {!isPending && currentProposal && !errorMessage && !is401 && (
        <ProposalContent
          proposal={currentProposal}
          onSuggestionClick={handleSuggestionClick}
        />
      )}

      {/* 空状态 */}
      {!currentProposal && !isPending && !errorMessage && !is401 && (
        <div className="text-center py-6 text-gray-400">
          <span className="text-4xl block mb-2 opacity-50" aria-hidden="true">✨</span>
          <p className="text-sm">
            {complaint.length < 10
              ? '请先输入至少10字的抱怨内容'
              : useRAG
                ? '点击"RAG 增强生成"，AI 将检索历史相似案例辅助分析'
                : '点击"生成提案"按钮，AI 将为你分析问题并提出建议'}
          </p>
        </div>
      )}
    </div>
  )
}

// 提案内容组件 - 独立封装避免渲染冲突
interface ProposalContentProps {
  proposal: ProposalData
  onSuggestionClick: (suggestion: string) => void
}

function ProposalContent({ proposal, onSuggestionClick }: ProposalContentProps) {
  // 安全获取数据，防止 undefined
  const summary = proposal?.summary || '暂无总结'
  const rootCause = proposal?.root_cause || '暂无分析'
  const shortTermSuggestions = Array.isArray(proposal?.short_term_suggestions)
    ? proposal.short_term_suggestions
    : []
  const longTermSuggestions = Array.isArray(proposal?.long_term_suggestions)
    ? proposal.long_term_suggestions
    : []

  return (
    <div className="space-y-4">
      {/* 问题总结 */}
      <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
        <h4 className="text-sm font-medium text-blue-700 dark:text-blue-300 mb-1">
          📋 问题总结
        </h4>
        <p className="text-sm text-gray-700 dark:text-gray-300">
          {summary}
        </p>
      </div>

      {/* 根因分析 */}
      <div className="p-3 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
        <h4 className="text-sm font-medium text-purple-700 dark:text-purple-300 mb-1">
          🔍 根因分析
        </h4>
        <p className="text-sm text-gray-700 dark:text-gray-300">
          {rootCause}
        </p>
      </div>

      {/* 可执行改进建议 */}
      {shortTermSuggestions.length > 0 && (
        <div className="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
          <h4 className="text-sm font-medium text-green-700 dark:text-green-300 mb-2">
            ✅ 可执行改进建议
          </h4>
          <ul className="space-y-2">
            {shortTermSuggestions.map((suggestion: string, index: number) => (
              <SuggestionItem
                key={`short-${index}`}
                index={index}
                suggestion={suggestion}
                colorScheme="green"
                onClick={onSuggestionClick}
              />
            ))}
          </ul>
        </div>
      )}

      {/* 长期优化建议 */}
      {longTermSuggestions.length > 0 && (
        <div className="p-3 bg-amber-50 dark:bg-amber-900/20 rounded-lg">
          <h4 className="text-sm font-medium text-amber-700 dark:text-amber-300 mb-2">
            🎯 长期优化建议
          </h4>
          <ul className="space-y-2">
            {longTermSuggestions.map((suggestion: string, index: number) => (
              <SuggestionItem
                key={`long-${index}`}
                index={index}
                suggestion={suggestion}
                colorScheme="amber"
                onClick={onSuggestionClick}
              />
            ))}
          </ul>
        </div>
      )}

      {/* 使用提示 */}
      <p className="text-xs text-gray-400 text-center">
        点击建议可快速填入改进建议框
      </p>
    </div>
  )
}

// 建议项组件 - 独立封装
interface SuggestionItemProps {
  index: number
  suggestion: string
  colorScheme: 'green' | 'amber'
  onClick: (suggestion: string) => void
}

function SuggestionItem({ index, suggestion, colorScheme, onClick }: SuggestionItemProps) {
  const handleClick = useCallback(() => {
    if (typeof suggestion === 'string' && suggestion) {
      onClick(suggestion)
    }
  }, [suggestion, onClick])

  const bgColor = colorScheme === 'green'
    ? 'bg-green-200 dark:bg-green-800'
    : 'bg-amber-200 dark:bg-amber-800'

  const textColor = colorScheme === 'green'
    ? 'text-green-700 dark:text-green-300'
    : 'text-amber-700 dark:text-amber-300'

  const hoverColor = colorScheme === 'green'
    ? 'hover:text-green-600 dark:hover:text-green-400'
    : 'hover:text-amber-600 dark:hover:text-amber-400'

  // 安全渲染文本，防止 undefined
  const displayText = typeof suggestion === 'string' ? suggestion : ''

  return (
    <li className="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300">
      <span className={`flex-shrink-0 w-5 h-5 ${bgColor} rounded-full flex items-center justify-center text-xs font-medium ${textColor}`}>
        {index + 1}
      </span>
      <button
        type="button"
        className={`text-left cursor-pointer ${hoverColor} bg-transparent border-none p-0 m-0 leading-relaxed`}
        onClick={handleClick}
      >
        {displayText}
      </button>
    </li>
  )
}

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { postsApi } from '../../api/posts'
import { CATEGORIES, EMOTION_TAGS, EMOTION_ICONS, CATEGORY_ICONS, type ModerationResult } from '../../types'
import AIProposal from '../../components/AIProposal'

export default function Publish() {
  const navigate = useNavigate()
  const [showAI, setShowAI] = useState(false)
  const [moderation, setModeration] = useState<ModerationResult | null>(null)
  const [pendingForce, setPendingForce] = useState(false)
  const [formData, setFormData] = useState({
    category: '',
    city: '',
    is_anonymous: false,
    emotion_tag: '',
    complaint_content: '',
    suggestion_content: '',
  })

  const createMutation = useMutation({
    mutationFn: (force: boolean) => postsApi.createPost(formData, force),
    onSuccess: (data) => {
      // code=1 表示 medium 风险警告
      if (data.code === 1 && data.data?.moderation) {
        setModeration(data.data.moderation)
        setPendingForce(true)
        createMutation.reset()
        return
      }
      // code=0 表示发布成功
      window.location.href = `/post/${data.data.id}`
    },
    onError: (error: any) => {
      // 403 高风险拦截 — 从 error response 中提取审核结果
      const detail = error?.response?.data?.detail
      if (detail?.data?.moderation) {
        setModeration(detail.data.moderation)
        setPendingForce(false) // high 风险不允许强制发布
        createMutation.reset()
      }
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setModeration(null)
    setPendingForce(false)
    createMutation.mutate(false)
  }

  const handleForcePublish = () => {
    setModeration(null)
    setPendingForce(false)
    createMutation.mutate(true)
  }

  const handleCancelPublish = () => {
    setModeration(null)
    setPendingForce(false)
  }

  const handleSuggestionSelect = (suggestion: string) => {
    setFormData((prev) => ({
      ...prev,
      suggestion_content: prev.suggestion_content
        ? prev.suggestion_content + '\n' + suggestion
        : suggestion,
    }))
  }

  return (
    <div className="max-w-2xl mx-auto">
      {/* 返回按钮 */}
      <button
        onClick={() => navigate(-1)}
        className="flex items-center gap-2 text-gray-500 hover:text-gray-700 dark:hover:text-gray-300 mb-4"
      >
        ← <span>返回</span>
      </button>

      <div className="card p-6">
        <h1 className="text-xl font-bold mb-6">发布诉求</h1>

        <form onSubmit={handleSubmit} className="space-y-5">
          {/* 分类 */}
          <div>
            <label className="block text-sm font-medium mb-2">分类 *</label>
            <div className="flex flex-wrap gap-2">
              {CATEGORIES.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setFormData({ ...formData, category: cat })}
                  className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                    formData.category === cat
                      ? 'bg-primary-500 text-white'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                  }`}
                >
                  {CATEGORY_ICONS[cat]} {cat}
                </button>
              ))}
            </div>
          </div>

          {/* 城市 */}
          <div>
            <label className="block text-sm font-medium mb-2">所在城市 *</label>
            <input
              type="text"
              value={formData.city}
              onChange={(e) => setFormData({ ...formData, city: e.target.value })}
              placeholder="请输入城市"
              className="input"
              required
            />
          </div>

          {/* 情绪标签 */}
          <div>
            <label className="block text-sm font-medium mb-2">情绪标签 *</label>
            <div className="flex gap-2">
              {EMOTION_TAGS.map((tag) => (
                <button
                  key={tag}
                  type="button"
                  onClick={() => setFormData({ ...formData, emotion_tag: tag })}
                  className={`px-4 py-2 rounded-full text-sm transition-colors ${
                    formData.emotion_tag === tag
                      ? 'bg-gray-800 dark:bg-gray-200 text-white dark:text-gray-800'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300'
                  }`}
                >
                  {EMOTION_ICONS[tag]} {tag}
                </button>
              ))}
            </div>
          </div>

          {/* 抱怨内容 */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="block text-sm font-medium">抱怨内容 *</label>
              <button
                type="button"
                onClick={() => setShowAI(!showAI)}
                className="flex items-center gap-1.5 text-sm text-primary-500 hover:text-primary-600 transition-colors"
              >
                ✨ {showAI ? '隐藏AI助手' : 'AI帮你写'}
              </button>
            </div>
            <textarea
              value={formData.complaint_content}
              onChange={(e) => setFormData({ ...formData, complaint_content: e.target.value })}
              placeholder="描述你遇到的问题（10-2000字）"
              className="input min-h-[120px] resize-none"
              required
              minLength={10}
              maxLength={2000}
            />
            <p className="text-xs text-gray-400 mt-1">
              {formData.complaint_content.length}/2000
            </p>
          </div>

          {/* AI 提案生成 */}
          {showAI && (
            <AIProposal
              complaint={formData.complaint_content}
              category={formData.category}
              city={formData.city}
              emotionTag={formData.emotion_tag}
              onSuggestionSelect={handleSuggestionSelect}
            />
          )}

          {/* 改进建议 */}
          <div>
            <label className="block text-sm font-medium mb-2">改进建议 *</label>
            <textarea
              value={formData.suggestion_content}
              onChange={(e) => setFormData({ ...formData, suggestion_content: e.target.value })}
              placeholder="提出你的改进建议（10-2000字）"
              className="input min-h-[120px] resize-none"
              required
              minLength={10}
              maxLength={2000}
            />
            <p className="text-xs text-gray-400 mt-1">
              {formData.suggestion_content.length}/2000
            </p>
          </div>

          {/* 匿名发布 */}
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={formData.is_anonymous}
              onChange={(e) => setFormData({ ...formData, is_anonymous: e.target.checked })}
              className="w-4 h-4 text-primary-500 rounded"
            />
            <span className="text-sm text-gray-600 dark:text-gray-400">匿名发布</span>
          </label>

          {/* 内容审核警告弹窗 */}
          {moderation && (
            <div className={`p-4 rounded-lg border ${
              moderation.risk_level === 'high'
                ? 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'
                : 'bg-amber-50 dark:bg-amber-900/20 border-amber-200 dark:border-amber-800'
            }`}>
              <div className="flex items-start gap-3">
                <span className="text-2xl">{moderation.risk_level === 'high' ? '🚫' : '⚠️'}</span>
                <div className="flex-1">
                  <h3 className={`font-bold mb-2 ${
                    moderation.risk_level === 'high'
                      ? 'text-red-800 dark:text-red-300'
                      : 'text-amber-800 dark:text-amber-300'
                  }`}>
                    {moderation.risk_level === 'high' ? '内容违规，禁止发布' : '内容审核提示'}
                  </h3>
                  <div className={`space-y-2 text-sm ${
                    moderation.risk_level === 'high'
                      ? 'text-red-700 dark:text-red-400'
                      : 'text-amber-700 dark:text-amber-400'
                  }`}>
                    <p>
                      <span className="font-medium">风险等级：</span>
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                        moderation.risk_level === 'high'
                          ? 'bg-red-200 text-red-800 dark:bg-red-900/50 dark:text-red-300'
                          : 'bg-amber-200 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300'
                      }`}>
                        {moderation.risk_level === 'high' ? '高风险 · 禁止发布' : '中风险 · 建议修改'}
                      </span>
                      <span className={`ml-2 text-xs ${
                        moderation.risk_level === 'high'
                          ? 'text-red-600 dark:text-red-500'
                          : 'text-amber-600 dark:text-amber-500'
                      }`}>
                        (风险分数: {moderation.score}/100)
                      </span>
                    </p>

                    {moderation.reasons.length > 0 && (
                      <div>
                        <p className="font-medium">风险原因：</p>
                        <ul className="list-disc list-inside ml-2 space-y-1">
                          {moderation.reasons.map((reason, i) => (
                            <li key={i}>{reason}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {moderation.suggestion && (
                      <div className="mt-1 p-2 rounded bg-white/50 dark:bg-black/20">
                        <p className="font-medium">💡 修改建议：</p>
                        <p className="mt-1">{moderation.suggestion}</p>
                      </div>
                    )}
                  </div>

                  <div className="flex gap-3 mt-4">
                    {moderation.risk_level !== 'high' && (
                      <button
                        type="button"
                        onClick={handleForcePublish}
                        className="px-4 py-2 bg-amber-500 hover:bg-amber-600 text-white rounded-lg text-sm font-medium transition-colors"
                      >
                        仍然发布
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={handleCancelPublish}
                      className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                        moderation.risk_level === 'high'
                          ? 'bg-red-600 hover:bg-red-700 text-white'
                          : 'bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300'
                      }`}
                    >
                      {moderation.risk_level === 'high' ? '返回修改' : '修改内容'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 错误提示（审核弹窗显示时隐藏） */}
          {createMutation.isError && !moderation && (
            <div className="p-3 bg-red-50 dark:bg-red-900/30 text-red-600 dark:text-red-400 rounded-lg text-sm">
              {(createMutation.error as any)?.response?.data?.detail?.message ||
                (createMutation.error as any)?.response?.data?.detail ||
                '发布失败，请检查表单或稍后重试'}
            </div>
          )}

          {/* 提交按钮 */}
          {!pendingForce && (
            <button
              type="submit"
              disabled={createMutation.isPending || !formData.category || !formData.emotion_tag}
              className="btn-primary w-full flex items-center justify-center gap-2"
            >
              {createMutation.isPending ? (
                <>
                  <span className="inline-block animate-spin">⏳</span>
                  审核中...
                </>
              ) : (
                '发布诉求'
              )}
            </button>
          )}
        </form>
      </div>
    </div>
  )
}

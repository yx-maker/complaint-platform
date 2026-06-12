import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { postsApi } from '../../api/posts'
import { exportApi } from '../../api/export'
import { useAuthStore } from '../../store/auth'
import { formatRelativeTime, formatNumber } from '../../utils/format'
import { EMOTION_COLORS, EMOTION_ICONS, CATEGORY_ICONS } from '../../types'
import { useState } from 'react'

export default function PostDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { isAuthenticated } = useAuthStore()
  const queryClient = useQueryClient()
  const [comment, setComment] = useState('')
  const [isAnonymous, setIsAnonymous] = useState(false)

  // 获取帖子详情
  const { data: postData, isLoading } = useQuery({
    queryKey: ['post', id],
    queryFn: () => postsApi.getPost(id!),
    enabled: !!id,
  })

  // 获取评论
  const { data: commentsData } = useQuery({
    queryKey: ['comments', id],
    queryFn: () => postsApi.getComments(id!),
    enabled: !!id,
  })

  const post = postData?.data

  // 点赞
  const likeMutation = useMutation({
    mutationFn: () =>
      post?.is_liked ? postsApi.unlikePost(id!) : postsApi.likePost(id!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['post', id] })
    },
  })

  // 发评论
  const commentMutation = useMutation({
    mutationFn: () => postsApi.createComment(id!, { content: comment, is_anonymous: isAnonymous }),
    onSuccess: () => {
      setComment('')
      queryClient.invalidateQueries({ queryKey: ['comments', id] })
      queryClient.invalidateQueries({ queryKey: ['post', id] })
    },
  })

  // 导出 PDF
  const exportPdfMutation = useMutation({
    mutationFn: () => exportApi.exportPDF(id!),
    onSuccess: (resp) => {
      const data = resp.data
      if (!data?.pdf_base64) {
        alert('PDF 导出失败：返回数据异常')
        return
      }
      // base64 转 Blob 并触发下载
      const byteChars = atob(data.pdf_base64)
      const byteArray = new Uint8Array(byteChars.length)
      for (let i = 0; i < byteChars.length; i++) {
        byteArray[i] = byteChars.charCodeAt(i)
      }
      const blob = new Blob([byteArray], { type: 'application/pdf' })
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = data.filename || `proposal_${new Date().toISOString().slice(0, 10)}.pdf`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
    },
    onError: () => {
      alert('PDF 导出失败，请稍后重试')
    },
  })

  if (isLoading) {
    return (
      <div className="text-center py-12">
        <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto"></div>
        <p className="mt-4 text-gray-500">加载中...</p>
      </div>
    )
  }

  if (!post) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500 mb-4">帖子不存在</p>
        <Link to="/" className="btn-primary">返回首页</Link>
      </div>
    )
  }

  const comments = commentsData?.data?.items || []
  const emotionColor = EMOTION_COLORS[post.emotion_tag] || { bg: 'bg-gray-100', text: 'text-gray-600' }

  return (
    <div className="max-w-2xl mx-auto space-y-4">
      {/* 返回按钮 */}
      <button
        onClick={() => navigate(-1)}
        className="flex items-center gap-2 text-gray-500 hover:text-gray-700 dark:hover:text-gray-300"
      >
        ←
        <span>返回</span>
      </button>

      {/* 帖子主体 */}
      <article className="card p-6">
        {/* 头部 */}
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 bg-gray-100 dark:bg-gray-700 rounded-full flex items-center justify-center">
            {post.is_anonymous ? (
              <span className="text-gray-400">👤</span>
            ) : post.author?.avatar_url ? (
              <img src={post.author.avatar_url} alt="" className="w-10 h-10 rounded-full" />
            ) : (
              <span className="text-lg font-bold text-primary-500">
                {post.author?.nickname?.charAt(0) || '?'}
              </span>
            )}
          </div>
          <div>
            <p className="font-medium">{post.is_anonymous ? '匿名用户' : post.author?.nickname}</p>
            <p className="text-xs text-gray-400">{formatRelativeTime(post.created_at)}</p>
          </div>
        </div>

        {/* 标签 */}
        <div className="flex flex-wrap items-center gap-2 mb-4">
          <span className="px-3 py-1 bg-gray-100 dark:bg-gray-700 rounded-full text-sm">
            {CATEGORY_ICONS[post.category]} {post.category}
          </span>
          <span className="flex items-center gap-1 text-sm text-gray-500">
            📍{post.city}
          </span>
          <span className={`px-3 py-1 rounded-full text-sm ${emotionColor.bg} ${emotionColor.text}`}>
            {EMOTION_ICONS[post.emotion_tag]} {post.emotion_tag}
          </span>
        </div>

        {/* 抱怨内容 */}
        <div className="mb-4">
          <h2 className="text-sm font-medium text-gray-500 mb-2">😤 抱怨内容</h2>
          <p className="text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{post.complaint_content}</p>
        </div>

        {/* 改进建议 */}
        <div className="bg-gray-50 dark:bg-gray-700/50 rounded-lg p-4 mb-4">
          <h2 className="text-sm font-medium text-gray-500 mb-2">💡 改进建议</h2>
          <p className="text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{post.suggestion_content}</p>
        </div>

        {/* 底部 */}
        <div className="flex items-center gap-4 pt-4 border-t border-gray-100 dark:border-gray-700">
          <button
            onClick={() => isAuthenticated && likeMutation.mutate()}
            disabled={!isAuthenticated || likeMutation.isPending}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${
              post.is_liked
                ? 'bg-red-50 dark:bg-red-900/30 text-red-500'
                : 'bg-gray-50 dark:bg-gray-700 text-gray-500 hover:text-red-500'
            }`}
          >
            {post.is_liked ? '❤️' : '🤍'}
            <span>{formatNumber(post.like_count)} 共鸣</span>
          </button>
          <span className="flex items-center gap-2 px-4 py-2 bg-gray-50 dark:bg-gray-700 rounded-lg text-gray-500">
            💬
            <span>{formatNumber(post.comment_count)} 评论</span>
          </span>
          {/* 导出 PDF 按钮 - 登录用户可见，后端校验权限 */}
          {isAuthenticated && (
            <button
              onClick={() => exportPdfMutation.mutate()}
              disabled={exportPdfMutation.isPending}
              className="flex items-center gap-2 px-4 py-2 bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 rounded-lg hover:bg-blue-100 dark:hover:bg-blue-900/50 transition-colors disabled:opacity-50"
            >
              📄
              <span>{exportPdfMutation.isPending ? '导出中...' : '导出 PDF'}</span>
            </button>
          )}
        </div>
      </article>

      {/* 评论区 */}
      <div className="card p-6">
        <h2 className="text-lg font-bold mb-4">评论 ({comments.length})</h2>

        {/* 评论输入 */}
        {isAuthenticated && (
          <div className="mb-6">
            <textarea
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="写下你的评论..."
              className="input min-h-[80px] resize-none mb-2"
            />
            <div className="flex items-center justify-between">
              <label className="flex items-center gap-2 text-sm text-gray-500 cursor-pointer">
                <input
                  type="checkbox"
                  checked={isAnonymous}
                  onChange={(e) => setIsAnonymous(e.target.checked)}
                  className="rounded"
                />
                匿名评论
              </label>
              <button
                onClick={() => commentMutation.mutate()}
                disabled={!comment.trim() || commentMutation.isPending}
                className="btn-primary text-sm flex items-center gap-1"
              >
                📤
                {commentMutation.isPending ? '发送中...' : '发送'}
              </button>
            </div>
          </div>
        )}

        {/* 评论列表 */}
        {comments.length === 0 ? (
          <div className="text-center py-8 text-gray-400">
            <span className="text-4xl mx-auto mb-3 opacity-50">💬</span>
            <p>暂无评论，快来抢沙发吧！</p>
          </div>
        ) : (
          <div className="space-y-4">
            {comments.map((c) => (
              <div key={c.id} className="flex gap-3">
                <div className="w-8 h-8 bg-gray-100 dark:bg-gray-700 rounded-full flex items-center justify-center flex-shrink-0">
                  {c.is_anonymous ? (
                    <span className="text-gray-400">👤</span>
                  ) : (
                    <span className="text-xs font-bold text-primary-500">
                      {c.author?.nickname?.charAt(0) || '?'}
                    </span>
                  )}
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-medium">
                      {c.is_anonymous ? '匿名用户' : c.author?.nickname}
                    </span>
                    <span className="text-xs text-gray-400">{formatRelativeTime(c.created_at)}</span>
                  </div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">{c.content}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

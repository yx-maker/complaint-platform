import { Link, useNavigate } from 'react-router-dom'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { postsApi } from '../api/posts'
import { useAuthStore } from '../store/auth'
import { formatRelativeTime, formatNumber } from '../utils/format'
import { EMOTION_COLORS, EMOTION_ICONS, CATEGORY_ICONS } from '../types'
import type { Post } from '../types'

interface PostCardProps {
  post: Post
}

export default function PostCard({ post }: PostCardProps) {
  const { isAuthenticated } = useAuthStore()
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  const likeMutation = useMutation({
    mutationFn: () =>
      post.is_liked ? postsApi.unlikePost(post.id) : postsApi.likePost(post.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['posts'] })
    },
  })

  const handleLike = (e: React.MouseEvent) => {
    e.preventDefault()
    if (!isAuthenticated) return
    likeMutation.mutate()
  }

  const emotionColor = EMOTION_COLORS[post.emotion_tag] || { bg: 'bg-gray-100', text: 'text-gray-600' }

  return (
    <Link to={`/post/${post.id}`} className="block">
      <article className="card p-4 hover:shadow-md transition-shadow">
        {/* 头部 */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-gray-100 dark:bg-gray-700 rounded-full flex items-center justify-center">
              {post.is_anonymous ? (
                <span className="text-gray-400">👤</span>
              ) : post.author?.avatar_url ? (
                <img src={post.author.avatar_url} alt="" className="w-9 h-9 rounded-full" />
              ) : (
                <span className="text-sm font-bold text-primary-500">
                  {post.author?.nickname?.charAt(0) || '?'}
                </span>
              )}
            </div>
            <div>
              <p className="text-sm font-medium">
                {post.is_anonymous ? '匿名用户' : post.author?.nickname}
              </p>
              <p className="text-xs text-gray-400">{formatRelativeTime(post.created_at)}</p>
            </div>
          </div>
          <span className="text-xs px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded-full">
            {CATEGORY_ICONS[post.category]} {post.category}
          </span>
        </div>

        {/* 标签 */}
        <div className="flex items-center gap-2 mb-2 flex-wrap">
          <span className="inline-flex items-center gap-1 text-xs text-gray-500">
            📍{post.city}
          </span>
          <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs ${emotionColor.bg} ${emotionColor.text}`}>
            {EMOTION_ICONS[post.emotion_tag]} {post.emotion_tag}
          </span>
          {post.topic_name && post.topic_id && (
            <span
              onClick={(e) => {
                e.stopPropagation()
                e.preventDefault()
                navigate(`/topic/${post.topic_id}`)
              }}
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs bg-primary-50 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 hover:bg-primary-100 dark:hover:bg-primary-900/50 transition-colors cursor-pointer"
            >
              🔥 {post.topic_name}
            </span>
          )}
        </div>

        {/* 内容 */}
        <p className="text-sm text-gray-700 dark:text-gray-300 mb-3 line-clamp-3">
          {post.complaint_content}
        </p>

        {/* 改进建议 */}
        <div className="bg-gray-50 dark:bg-gray-700/50 rounded-lg p-3 mb-3">
          <p className="text-xs text-gray-500 mb-1">💡 改进建议</p>
          <p className="text-sm text-gray-600 dark:text-gray-400 line-clamp-2">
            {post.suggestion_content}
          </p>
        </div>

        {/* 底部 */}
        <div className="flex items-center gap-4 pt-2 border-t border-gray-100 dark:border-gray-700">
          <button
            onClick={handleLike}
            disabled={likeMutation.isPending}
            className={`flex items-center gap-1.5 text-sm transition-colors ${
              post.is_liked ? 'text-red-500' : 'text-gray-400 hover:text-red-500'
            }`}
          >
            {post.is_liked ? '❤️' : '🤍'}
            {formatNumber(post.like_count)}
          </button>
          <span className="flex items-center gap-1.5 text-sm text-gray-400">
            💬
            {formatNumber(post.comment_count)}
          </span>
        </div>
      </article>
    </Link>
  )
}

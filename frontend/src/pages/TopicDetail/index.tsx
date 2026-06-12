import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { topicsApi } from '../../api/topics'
import PostCard from '../../components/PostCard'
import { formatNumber } from '../../utils/format'
import type { Post } from '../../types'

export default function TopicDetail() {
  const { id } = useParams<{ id: string }>()
  const [sort, setSort] = useState<'latest' | 'hottest'>('latest')

  // 获取话题详情
  const { data: topicData, isLoading: topicLoading } = useQuery({
    queryKey: ['topic', id],
    queryFn: () => topicsApi.getTopic(id!),
    enabled: !!id,
  })

  // 获取话题下的帖子
  const { data: postsData, isLoading: postsLoading } = useQuery({
    queryKey: ['topicPosts', id, sort],
    queryFn: () => topicsApi.getTopicPosts(id!, { sort }),
    enabled: !!id,
  })

  const topic = topicData?.data
  const posts = postsData?.data?.items || []

  if (topicLoading) {
    return (
      <div className="text-center py-12">
        <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto"></div>
        <p className="mt-4 text-gray-500">加载中...</p>
      </div>
    )
  }

  if (!topic) {
    return (
      <div className="text-center py-12">
        <p className="text-4xl mb-4">🔍</p>
        <p className="text-gray-500">话题不存在</p>
        <Link to="/" className="text-primary-500 hover:underline mt-2 inline-block">
          返回首页
        </Link>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* 返回按钮 */}
      <Link
        to="/"
        className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-primary-500 transition-colors"
      >
        ← 返回首页
      </Link>

      {/* 话题头部 */}
      <div className="card p-6">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">
              {topic.name}
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mt-2">
              {topic.summary}
            </p>
          </div>
        </div>

        {/* 统计信息 */}
        <div className="flex items-center gap-6 mt-4 pt-4 border-t border-gray-100 dark:border-gray-700">
          <div className="text-center">
            <p className="text-2xl font-bold text-primary-500">
              {formatNumber(topic.post_count)}
            </p>
            <p className="text-xs text-gray-500">相关诉求</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-red-500">
              {formatNumber(topic.total_likes)}
            </p>
            <p className="text-xs text-gray-500">共鸣数</p>
          </div>
        </div>
      </div>

      {/* 排序切换 */}
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">相关诉求</h2>
        <div className="flex gap-2">
          <button
            onClick={() => setSort('latest')}
            className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
              sort === 'latest'
                ? 'bg-primary-500 text-white'
                : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
            }`}
          >
            🕐 最新
          </button>
          <button
            onClick={() => setSort('hottest')}
            className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
              sort === 'hottest'
                ? 'bg-primary-500 text-white'
                : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
            }`}
          >
            🔥 最热
          </button>
        </div>
      </div>

      {/* 帖子列表 */}
      {postsLoading ? (
        <div className="text-center py-12">
          <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto"></div>
          <p className="mt-4 text-gray-500">加载中...</p>
        </div>
      ) : posts.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <p className="text-4xl mb-4">📝</p>
          <p>暂无相关诉求</p>
        </div>
      ) : (
        <div className="space-y-4">
          {posts.map((post: Post) => (
            <PostCard key={post.id} post={post} />
          ))}
        </div>
      )}
    </div>
  )
}

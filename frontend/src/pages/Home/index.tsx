import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { postsApi } from '../../api/posts'
import PostCard from '../../components/PostCard'
import HotTopics from '../../components/HotTopics'
import { CATEGORIES, EMOTION_TAGS, EMOTION_ICONS } from '../../types'
import type { Post } from '../../types'

export default function Home() {
  const [filters, setFilters] = useState({
    category: '',
    emotion: '',
    sort: 'latest',
  })

  const { data, isLoading, error } = useQuery({
    queryKey: ['posts', filters],
    queryFn: () => postsApi.getPosts({
      category: filters.category || undefined,
      emotion: filters.emotion || undefined,
      sort: filters.sort,
    }),
  })

  const posts = data?.data?.items || []

  return (
    <div className="space-y-6">
      {/* 标题 */}
      <div className="text-center">
        <h1 className="text-2xl font-bold mb-2">吐槽诉求平台</h1>
        <p className="text-gray-500 dark:text-gray-400">表达不满，提出建议，让世界变得更好</p>
      </div>

      {/* 主内容区 - 左右布局 */}
      <div className="flex gap-6">
        {/* 左侧 - 帖子列表 */}
        <div className="flex-1 space-y-6">
          {/* 筛选栏 */}
          <div className="card p-4 space-y-3">
            {/* 分类 */}
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => setFilters({ ...filters, category: '' })}
                className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                  !filters.category
                    ? 'bg-primary-500 text-white'
                    : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                }`}
              >
                全部
              </button>
              {CATEGORIES.map((cat) => (
                <button
                  key={cat}
                  onClick={() => setFilters({ ...filters, category: cat })}
                  className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                    filters.category === cat
                      ? 'bg-primary-500 text-white'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>

            {/* 情绪和排序 */}
            <div className="flex items-center justify-between">
              <div className="flex gap-2">
                {EMOTION_TAGS.map((tag) => (
                  <button
                    key={tag}
                    onClick={() => setFilters({ ...filters, emotion: filters.emotion === tag ? '' : tag })}
                    className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                      filters.emotion === tag
                        ? 'bg-gray-800 dark:bg-gray-200 text-white dark:text-gray-800'
                        : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300'
                    }`}
                  >
                    {EMOTION_ICONS[tag]} {tag}
                  </button>
                ))}
              </div>
              <button
                onClick={() => setFilters({ ...filters, sort: filters.sort === 'latest' ? 'hottest' : 'latest' })}
                className="text-sm text-gray-500 hover:text-primary-500 transition-colors"
              >
                {filters.sort === 'latest' ? '🕐 最新' : '🔥 最热'}
              </button>
            </div>
          </div>

          {/* 帖子列表 */}
          {isLoading ? (
            <div className="text-center py-12">
              <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto"></div>
              <p className="mt-4 text-gray-500">加载中...</p>
            </div>
          ) : error ? (
            <div className="text-center py-12 text-red-500">加载失败，请稍后重试</div>
          ) : posts.length === 0 ? (
            <div className="text-center py-12 text-gray-500">
              <p className="text-4xl mb-4">📝</p>
              <p>暂无相关帖子</p>
            </div>
          ) : (
            <div className="space-y-4">
              {posts.map((post: Post) => (
                <PostCard key={post.id} post={post} />
              ))}
            </div>
          )}
        </div>

        {/* 右侧 - 热门话题（桌面端显示） */}
        <div className="hidden lg:block w-72 flex-shrink-0">
          <div className="sticky top-20">
            <HotTopics limit={10} />
          </div>
        </div>
      </div>

      {/* 移动端热门话题 */}
      <div className="lg:hidden">
        <HotTopics limit={5} />
      </div>
    </div>
  )
}

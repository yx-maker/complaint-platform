import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { topicsApi } from '../api/topics'
import { formatNumber } from '../utils/format'
import type { Topic } from '../types'

interface HotTopicsProps {
  limit?: number
}

export default function HotTopics({ limit = 10 }: HotTopicsProps) {
  const { data, isLoading, error } = useQuery({
    queryKey: ['hotTopics'],
    queryFn: () => topicsApi.getHotTopics(limit),
    staleTime: 2 * 60 * 1000, // 2 minutes
  })

  const topics = data?.data?.items || []

  if (isLoading) {
    return (
      <div className="card p-4">
        <h3 className="text-base font-bold mb-3 flex items-center gap-2">
          🔥 热门话题
        </h3>
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="animate-pulse">
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4 mb-2"></div>
              <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-1/2"></div>
            </div>
          ))}
        </div>
      </div>
    )
  }

  if (error || topics.length === 0) {
    return null
  }

  return (
    <div className="card p-4">
      <h3 className="text-base font-bold mb-3 flex items-center gap-2">
        🔥 热门话题
      </h3>
      <div className="space-y-2">
        {topics.map((topic, index) => (
          <TopicItem key={topic.id} topic={topic} rank={index + 1} />
        ))}
      </div>
    </div>
  )
}

function TopicItem({ topic, rank }: { topic: Topic; rank: number }) {
  const rankColors: Record<number, string> = {
    1: 'bg-red-500 text-white',
    2: 'bg-orange-500 text-white',
    3: 'bg-yellow-500 text-white',
  }

  const rankColor = rankColors[rank] || 'bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300'

  return (
    <Link
      to={`/topic/${topic.id}`}
      className="flex items-start gap-3 p-2 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors group"
    >
      {/* 排名 */}
      <span
        className={`flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${rankColor}`}
      >
        {rank}
      </span>

      {/* 内容 */}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-800 dark:text-gray-200 group-hover:text-primary-500 transition-colors truncate">
          {topic.name}
        </p>
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5 line-clamp-1">
          {topic.summary}
        </p>
        <div className="flex items-center gap-3 mt-1">
          <span className="text-xs text-gray-400">
            📝 {formatNumber(topic.post_count)} 诉求
          </span>
          <span className="text-xs text-gray-400">
            ❤️ {formatNumber(topic.total_likes)}
          </span>
        </div>
      </div>
    </Link>
  )
}

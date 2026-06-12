// API响应类型
export interface ApiResponse<T> {
  code: number
  message: string
  data: T
  errors?: Array<{ field: string; message: string }>
}

// 分页响应
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

// 用户
export interface User {
  id: string
  username: string
  nickname: string
  email: string
  avatar_url: string | null
  city: string | null
  created_at: string
}

// 令牌响应
export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

// 内容审核结果
export interface ModerationResult {
  risk_level: string
  score: number
  reasons: string[]
  suggestion: string
}

// 帖子
export interface Post {
  id: string
  author: User | null
  topic_id: string | null
  topic_name: string | null
  is_anonymous: boolean
  category: string
  city: string
  emotion_tag: string
  complaint_content: string
  suggestion_content: string
  ai_suggestion: string | null
  like_count: number
  comment_count: number
  is_liked: boolean
  moderation?: ModerationResult
  created_at: string
  updated_at: string
}

// 热门话题
export interface Topic {
  id: string
  name: string
  summary: string
  post_count: number
  total_likes: number
  created_at: string
}

// 评论
export interface Comment {
  id: string
  post_id: string
  author: User | null
  is_anonymous: boolean
  content: string
  parent_id: string | null
  created_at: string
  updated_at: string
}

// 创建帖子请求
export interface CreatePostRequest {
  category: string
  city: string
  is_anonymous: boolean
  emotion_tag: string
  complaint_content: string
  suggestion_content: string
}

// 创建评论请求
export interface CreateCommentRequest {
  content: string
  parent_id?: string
  is_anonymous: boolean
}

// 常量
export const CATEGORIES = ['民生', '职场', '教育', '消费', '交通', '租房', '数码', '城市基建', '其他']
export const EMOTION_TAGS = ['愤怒', '无奈', '失望', '憋屈']

export const EMOTION_COLORS: Record<string, { bg: string; text: string }> = {
  '愤怒': { bg: 'bg-red-100 dark:bg-red-900/30', text: 'text-red-600 dark:text-red-400' },
  '无奈': { bg: 'bg-yellow-100 dark:bg-yellow-900/30', text: 'text-yellow-600 dark:text-yellow-400' },
  '失望': { bg: 'bg-purple-100 dark:bg-purple-900/30', text: 'text-purple-600 dark:text-purple-400' },
  '憋屈': { bg: 'bg-blue-100 dark:bg-blue-900/30', text: 'text-blue-600 dark:text-blue-400' },
}

export const EMOTION_ICONS: Record<string, string> = {
  '愤怒': '😠',
  '无奈': '😮‍💨',
  '失望': '😞',
  '憋屈': '😤',
}

export const CATEGORY_ICONS: Record<string, string> = {
  '民生': '🏠',
  '职场': '💼',
  '教育': '📚',
  '消费': '🛒',
  '交通': '🚗',
  '租房': '🏢',
  '数码': '📱',
  '城市基建': '🏗️',
  '其他': '📝',
}

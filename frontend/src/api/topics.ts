import apiClient from './client'
import type { ApiResponse, Topic, Post, PaginatedResponse } from '../types'

export interface TopicListResponse {
  items: Topic[]
  total: number
}

export const topicsApi = {
  // 获取热门话题榜
  getHotTopics: async (limit?: number): Promise<ApiResponse<TopicListResponse>> => {
    const response = await apiClient.get('/topics', { params: { limit } })
    return response.data
  },

  // 获取话题详情
  getTopic: async (id: string): Promise<ApiResponse<Topic>> => {
    const response = await apiClient.get(`/topics/${id}`)
    return response.data
  },

  // 获取话题下的帖子
  getTopicPosts: async (id: string, params?: {
    page?: number
    page_size?: number
    sort?: string
  }): Promise<ApiResponse<PaginatedResponse<Post>>> => {
    const response = await apiClient.get(`/topics/${id}/posts`, { params })
    return response.data
  },
}

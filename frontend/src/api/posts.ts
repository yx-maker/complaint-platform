import apiClient from './client'
import type { ApiResponse, PaginatedResponse, Post, CreatePostRequest, Comment, CreateCommentRequest } from '../types'

export const postsApi = {
  // 获取帖子列表
  getPosts: async (params?: {
    page?: number
    page_size?: number
    category?: string
    city?: string
    emotion?: string
    keyword?: string
    sort?: string
  }): Promise<ApiResponse<PaginatedResponse<Post>>> => {
    const response = await apiClient.get('/posts', { params })
    return response.data
  },

  // 获取帖子详情
  getPost: async (id: string): Promise<ApiResponse<Post>> => {
    const response = await apiClient.get(`/posts/${id}`)
    return response.data
  },

  // 创建帖子（AI 审核需要较长时间）
  createPost: async (data: CreatePostRequest, force?: boolean): Promise<ApiResponse<Post>> => {
    const params = force ? { force: true } : undefined
    const response = await apiClient.post('/posts', data, { params, timeout: 120000 })
    return response.data
  },

  // 更新帖子
  updatePost: async (id: string, data: Partial<CreatePostRequest>): Promise<ApiResponse<Post>> => {
    const response = await apiClient.put(`/posts/${id}`, data)
    return response.data
  },

  // 删除帖子
  deletePost: async (id: string): Promise<ApiResponse<{ message: string }>> => {
    const response = await apiClient.delete(`/posts/${id}`)
    return response.data
  },

  // 点赞帖子
  likePost: async (id: string): Promise<ApiResponse<{ message: string }>> => {
    const response = await apiClient.post(`/posts/${id}/like`)
    return response.data
  },

  // 取消点赞
  unlikePost: async (id: string): Promise<ApiResponse<{ message: string }>> => {
    const response = await apiClient.delete(`/posts/${id}/like`)
    return response.data
  },

  // 获取评论列表
  getComments: async (postId: string, params?: {
    page?: number
    page_size?: number
  }): Promise<ApiResponse<PaginatedResponse<Comment>>> => {
    const response = await apiClient.get(`/posts/${postId}/comments`, { params })
    return response.data
  },

  // 创建评论
  createComment: async (postId: string, data: CreateCommentRequest): Promise<ApiResponse<Comment>> => {
    const response = await apiClient.post(`/posts/${postId}/comments`, data)
    return response.data
  },

  // 获取我的帖子
  getMyPosts: async (params?: { page?: number }): Promise<ApiResponse<PaginatedResponse<Post>>> => {
    const response = await apiClient.get('/users/me/posts', { params })
    return response.data
  },

  // 获取我的点赞
  getMyLikes: async (params?: { page?: number }): Promise<ApiResponse<PaginatedResponse<Post>>> => {
    const response = await apiClient.get('/users/me/likes', { params })
    return response.data
  },
}

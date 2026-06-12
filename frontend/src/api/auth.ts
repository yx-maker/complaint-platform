import apiClient from './client'
import type { ApiResponse, TokenResponse, User } from '../types'

export const authApi = {
  register: async (data: {
    username: string
    email: string
    password: string
    nickname: string
    city?: string
  }): Promise<ApiResponse<User>> => {
    const response = await apiClient.post('/auth/register', data)
    return response.data
  },

  login: async (data: {
    email: string
    password: string
  }): Promise<ApiResponse<TokenResponse>> => {
    const response = await apiClient.post('/auth/login', data)
    return response.data
  },

  getMe: async (): Promise<ApiResponse<User>> => {
    const response = await apiClient.get('/auth/me')
    return response.data
  },

  updateProfile: async (data: {
    nickname?: string
    city?: string
    avatar_url?: string
  }): Promise<ApiResponse<User>> => {
    const response = await apiClient.put('/users/me', data)
    return response.data
  },
}

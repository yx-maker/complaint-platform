import apiClient from './client'
import type { ApiResponse, User } from '../types'

export interface LocationData {
  city: string
  region: string
  country: string
  ip: string
  message?: string
}

export interface UpdateProfileRequest {
  nickname?: string
  city?: string
  avatar_url?: string
}

export const usersApi = {
  /** 根据 IP 检测用户所在城市 */
  detectLocation: async (): Promise<ApiResponse<LocationData>> => {
    const response = await apiClient.get('/users/location')
    return response.data
  },

  /** 获取当前用户信息 */
  getMe: async (): Promise<ApiResponse<User>> => {
    const response = await apiClient.get('/users/me')
    return response.data
  },

  /** 更新用户信息 */
  updateProfile: async (data: UpdateProfileRequest): Promise<ApiResponse<User>> => {
    const response = await apiClient.put('/users/me', data)
    return response.data
  },
}

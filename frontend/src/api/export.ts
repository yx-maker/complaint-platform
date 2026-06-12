import apiClient from './client'
import type { ApiResponse } from '../types'

export interface PDFExportData {
  pdf_base64: string
  filename: string
  size: number
}

export const exportApi = {
  /**
   * 导出诉求为 PDF 建议书
   * 返回 base64 编码的 PDF 数据
   */
  exportPDF: async (postId: string): Promise<ApiResponse<PDFExportData>> => {
    const response = await apiClient.post(`/export/pdf/${postId}`, null, {
      timeout: 30000, // 30 秒超时
    })
    return response.data
  },
}

import { formatDistanceToNow } from 'date-fns'
import { zhCN } from 'date-fns/locale'

/**
 * 格式化相对时间
 * 后端返回 UTC 时间（无时区标识），需要正确解析
 */
export function formatRelativeTime(date: string): string {
  if (!date) return ''

  // 解析日期字符串
  let parsedDate: Date

  // 如果是 ISO 格式且没有时区标识（如 2026-06-10T13:35:58.801387）
  // 则视为 UTC 时间
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/.test(date) && !date.includes('Z') && !date.includes('+')) {
    // 添加 Z 标识表示 UTC
    parsedDate = new Date(date + 'Z')
  } else {
    parsedDate = new Date(date)
  }

  // 检查日期是否有效
  if (isNaN(parsedDate.getTime())) {
    return ''
  }

  return formatDistanceToNow(parsedDate, {
    addSuffix: true,
    locale: zhCN,
  })
}

/**
 * 格式化数字
 */
export function formatNumber(num: number): string {
  if (num >= 10000) {
    return (num / 10000).toFixed(1) + '万'
  }
  return num.toLocaleString('zh-CN')
}

/**
 * 格式化完整日期时间
 */
export function formatDateTime(date: string): string {
  if (!date) return ''

  let parsedDate: Date

  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/.test(date) && !date.includes('Z') && !date.includes('+')) {
    parsedDate = new Date(date + 'Z')
  } else {
    parsedDate = new Date(date)
  }

  if (isNaN(parsedDate.getTime())) {
    return ''
  }

  // 转换为本地时间显示
  return parsedDate.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

import { Link } from 'react-router-dom'
import { useAuthStore } from '../../store/auth'
import { useState, useEffect } from 'react'

export default function Header() {
  const { user, isAuthenticated, logout } = useAuthStore()
  const [isDark, setIsDark] = useState(false)

  useEffect(() => {
    const saved = localStorage.getItem('theme')
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
    const shouldBeDark = saved === 'dark' || (!saved && prefersDark)
    setIsDark(shouldBeDark)
    document.documentElement.classList.toggle('dark', shouldBeDark)
  }, [])

  const toggleDark = () => {
    const newIsDark = !isDark
    setIsDark(newIsDark)
    document.documentElement.classList.toggle('dark', newIsDark)
    localStorage.setItem('theme', newIsDark ? 'dark' : 'light')
  }

  return (
    <header className="sticky top-0 z-50 bg-white/80 dark:bg-gray-900/80 backdrop-blur-sm border-b border-gray-200 dark:border-gray-700">
      <div className="max-w-4xl mx-auto px-4 h-14 flex items-center justify-between">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2 font-bold text-xl">
          <span className="text-primary-500">吐槽</span>
          <span className="text-gray-600 dark:text-gray-300">诉求</span>
        </Link>

        {/* 右侧 */}
        <div className="flex items-center gap-3">
          {/* 暗黑模式切换 */}
          <button
            onClick={toggleDark}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            {isDark ? '☀️' : '🌙'}
          </button>

          {isAuthenticated ? (
            <>
              <Link
                to="/publish"
                className="btn-primary flex items-center gap-1.5 text-sm"
              >
                ✍️
                <span className="hidden sm:inline">发布</span>
              </Link>

              <Link
                to="/profile"
                className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
              >
                <div className="w-8 h-8 bg-primary-100 dark:bg-primary-900 rounded-full flex items-center justify-center">
                  {user?.avatar_url ? (
                    <img src={user.avatar_url} alt="" className="w-8 h-8 rounded-full" />
                  ) : (
                    <span className="text-primary-600 dark:text-primary-400">👤</span>
                  )}
                </div>
              </Link>

              <button
                onClick={logout}
                className="p-2 text-gray-500 hover:text-red-500 transition-colors"
                title="退出登录"
              >
                🚪
              </button>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Link to="/login" className="btn-secondary text-sm">
                登录
              </Link>
              <Link to="/register" className="btn-primary text-sm">
                注册
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}

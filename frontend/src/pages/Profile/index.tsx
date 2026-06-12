import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '../../store/auth'
import { postsApi } from '../../api/posts'
import { usersApi } from '../../api/users'
import PostCard from '../../components/PostCard'

export default function Profile() {
  const { user } = useAuthStore()
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<'posts' | 'likes'>('posts')
  const [isEditing, setIsEditing] = useState(false)
  const [editForm, setEditForm] = useState({
    nickname: user?.nickname || '',
    city: user?.city || '',
    avatar_url: user?.avatar_url || '',
  })
  const [saveMsg, setSaveMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null)

  // 获取我的帖子
  const { data: myPostsData, isLoading: isLoadingPosts } = useQuery({
    queryKey: ['myPosts'],
    queryFn: () => postsApi.getMyPosts(),
    enabled: activeTab === 'posts',
  })

  // 获取我的点赞
  const { data: myLikesData, isLoading: isLoadingLikes } = useQuery({
    queryKey: ['myLikes'],
    queryFn: () => postsApi.getMyLikes(),
    enabled: activeTab === 'likes',
  })

  // IP 定位
  const { data: locationData } = useQuery({
    queryKey: ['location'],
    queryFn: () => usersApi.detectLocation(),
    staleTime: 5 * 60 * 1000,
  })

  // 保存个人信息
  const updateMutation = useMutation({
    mutationFn: () =>
      usersApi.updateProfile({
        nickname: editForm.nickname,
        city: editForm.city,
        avatar_url: editForm.avatar_url || undefined,
      }),
    onSuccess: (resp) => {
      setSaveMsg({ type: 'ok', text: '保存成功' })
      setIsEditing(false)
      // 刷新 auth store 中的用户信息
      queryClient.invalidateQueries({ queryKey: ['location'] })
      // 手动更新 store
      useAuthStore.setState({ user: resp.data })
      setTimeout(() => setSaveMsg(null), 3000)
    },
    onError: () => {
      setSaveMsg({ type: 'err', text: '保存失败，请稍后重试' })
      setTimeout(() => setSaveMsg(null), 3000)
    },
  })

  const handleStartEdit = () => {
    setEditForm({
      nickname: user?.nickname || '',
      city: user?.city || '',
      avatar_url: user?.avatar_url || '',
    })
    setIsEditing(true)
    setSaveMsg(null)
  }

  const handleAutoFillCity = () => {
    const detected = locationData?.data?.city
    if (detected) {
      setEditForm((prev) => ({ ...prev, city: detected }))
    }
  }

  const posts = activeTab === 'posts' ? myPostsData?.data?.items || [] : myLikesData?.data?.items || []
  const isLoading = activeTab === 'posts' ? isLoadingPosts : isLoadingLikes

  return (
    <div className="space-y-6">
      {/* 用户信息卡片 */}
      <div className="card p-6">
        {isEditing ? (
          /* ---- 编辑模式 ---- */
          <div className="space-y-4">
            <h2 className="text-lg font-bold mb-2">编辑个人信息</h2>

            {/* 头像 URL */}
            <div>
              <label className="block text-sm font-medium mb-1">头像链接</label>
              <input
                type="url"
                value={editForm.avatar_url}
                onChange={(e) => setEditForm({ ...editForm, avatar_url: e.target.value })}
                placeholder="https://example.com/avatar.jpg（可选）"
                className="input"
              />
            </div>

            {/* 昵称 */}
            <div>
              <label className="block text-sm font-medium mb-1">昵称 *</label>
              <input
                type="text"
                value={editForm.nickname}
                onChange={(e) => setEditForm({ ...editForm, nickname: e.target.value })}
                placeholder="请输入昵称"
                className="input"
                maxLength={50}
              />
            </div>

            {/* 城市 */}
            <div>
              <label className="block text-sm font-medium mb-1">所在城市</label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={editForm.city}
                  onChange={(e) => setEditForm({ ...editForm, city: e.target.value })}
                  placeholder="请输入城市"
                  className="input flex-1"
                  maxLength={50}
                />
                <button
                  type="button"
                  onClick={handleAutoFillCity}
                  disabled={!locationData?.data?.city}
                  className="px-3 py-2 text-sm bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 rounded-lg hover:bg-blue-100 dark:hover:bg-blue-900/50 transition-colors disabled:opacity-50 whitespace-nowrap"
                >
                  📍 自动定位
                </button>
              </div>
              {locationData?.data?.city && (
                <p className="text-xs text-gray-400 mt-1">
                  检测到：{locationData.data.city}
                  {locationData.data.region ? `，${locationData.data.region}` : ''}
                </p>
              )}
            </div>

            {/* 按钮 */}
            <div className="flex gap-3 pt-2">
              <button
                onClick={() => updateMutation.mutate()}
                disabled={updateMutation.isPending || !editForm.nickname.trim()}
                className="btn-primary px-6 flex items-center gap-2"
              >
                {updateMutation.isPending ? '保存中...' : '保存'}
              </button>
              <button
                onClick={() => setIsEditing(false)}
                className="px-6 py-2 bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
              >
                取消
              </button>
            </div>
          </div>
        ) : (
          /* ---- 展示模式 ---- */
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 bg-primary-100 dark:bg-primary-900 rounded-full flex items-center justify-center">
                {user?.avatar_url ? (
                  <img src={user.avatar_url} alt="" className="w-16 h-16 rounded-full" />
                ) : (
                  <span className="text-4xl text-primary-500">👤</span>
                )}
              </div>
              <div>
                <h1 className="text-xl font-bold">{user?.nickname}</h1>
                <p className="text-gray-500 dark:text-gray-400">@{user?.username}</p>
                {user?.city && (
                  <p className="text-sm text-gray-400">📍 {user.city}</p>
                )}
              </div>
            </div>
            <button
              onClick={handleStartEdit}
              className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
            >
              ✏️ 编辑
            </button>
          </div>
        )}

        {/* 保存提示 */}
        {saveMsg && (
          <div
            className={`mt-3 p-2 rounded text-sm ${
              saveMsg.type === 'ok'
                ? 'bg-green-50 dark:bg-green-900/30 text-green-600 dark:text-green-400'
                : 'bg-red-50 dark:bg-red-900/30 text-red-600 dark:text-red-400'
            }`}
          >
            {saveMsg.text}
          </div>
        )}
      </div>

      {/* 标签页 */}
      <div className="flex border-b border-gray-200 dark:border-gray-700">
        <button
          onClick={() => setActiveTab('posts')}
          className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'posts'
              ? 'border-primary-500 text-primary-500'
              : 'border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
          }`}
        >
          📄
          我的帖子
        </button>
        <button
          onClick={() => setActiveTab('likes')}
          className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'likes'
              ? 'border-primary-500 text-primary-500'
              : 'border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
          }`}
        >
          ❤️
          我的点赞
        </button>
      </div>

      {/* 内容列表 */}
      {isLoading ? (
        <div className="text-center py-12">
          <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto"></div>
          <p className="mt-4 text-gray-500">加载中...</p>
        </div>
      ) : posts.length === 0 ? (
        <div className="text-center py-12 text-gray-400">
          <p className="text-4xl mb-4">📝</p>
          <p>{activeTab === 'posts' ? '还没有发布过帖子' : '还没有点赞过帖子'}</p>
        </div>
      ) : (
        <div className="space-y-4">
          {posts.map((post) => (
            <PostCard key={post.id} post={post} />
          ))}
        </div>
      )}
    </div>
  )
}

import { Component, type ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
}

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false }

  static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-[40vh] flex flex-col items-center justify-center text-gray-500">
          <p className="text-4xl mb-4">😵</p>
          <p className="mb-4">页面渲染出错了</p>
          <button
            onClick={() => window.location.reload()}
            className="btn-primary text-sm"
          >
            刷新页面
          </button>
        </div>
      )
    }
    return this.props.children
  }
}

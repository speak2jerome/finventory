import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from 'react'
import apiClient from '@/lib/api/client.ts'
import { setTokens, clearTokens, getAccessToken, getRefreshToken } from '@/lib/auth.ts'
import { authApi } from '@/lib/api/endpoints/auth.ts'
import { setUserFeatures, clearUserFeatures } from '@/lib/permissions.ts'
import type { LoginRequest, SignupCompleteRequest, UserBasic } from '@/types/auth.ts'

interface AuthState {
  user: UserBasic | null
  isAuthenticated: boolean
  isLoading: boolean
}

interface LoginExtras {
  /** Set true to confirm eviction of the oldest session when the
   *  backend has reported a 409 session_limit_exceeded error. */
  confirmSessionEvict?: boolean
}

interface AuthContextType extends AuthState {
  login: (credentials: LoginRequest, extras?: LoginExtras) => Promise<void>
  completeSignup: (data: SignupCompleteRequest) => Promise<void>
  logout: () => Promise<void>
  updateUser: (user: UserBasic) => void
  refreshProfile: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    isAuthenticated: false,
    isLoading: true,
  })

  const fetchProfile = useCallback(async () => {
    try {
      const { data } = await apiClient.get('/users/me/')
      try {
        const { data: featuresData } = await apiClient.get('/users/me/features/')
        setUserFeatures(featuresData.features || [])
        data.features = featuresData.features || []
      } catch {
        // Features endpoint may not be available yet
        setUserFeatures(data.features || [])
      }
      setState({
        user: data,
        isAuthenticated: true,
        isLoading: false,
      })
    } catch {
      clearTokens()
      clearUserFeatures()
      setState({
        user: null,
        isAuthenticated: false,
        isLoading: false,
      })
    }
  }, [])

  useEffect(() => {
    const token = getAccessToken()
    if (token) {
      fetchProfile()
    } else {
      setState(prev => ({ ...prev, isLoading: false }))
    }
  }, [fetchProfile])

  const login = useCallback(async (credentials: LoginRequest, extras?: LoginExtras) => {
    const body: Record<string, unknown> = { ...credentials }
    if (extras?.confirmSessionEvict) {
      body.confirm_session_evict = true
    }
    const { data } = await apiClient.post('/auth/login/', body)
    setTokens(data.access, data.refresh)
    // The login response carries features at the top level
    // (alongside the user object) — merge them onto user so React
    // components can subscribe via useAuth().user.features instead
    // of reaching into the separate module-level permissions store.
    const features: string[] = data.features || data.user?.features || []
    setUserFeatures(features)
    setState({
      user: { ...data.user, features },
      isAuthenticated: true,
      isLoading: false,
    })
  }, [])

  const completeSignup = useCallback(async (signupData: SignupCompleteRequest) => {
    const data = await authApi.signupComplete(signupData)
    setTokens(data.tokens.access, data.tokens.refresh)
    // Same merge as the login path so the new account immediately
    // has its features available on the user record.
    const features: string[] = data.user?.features || []
    setUserFeatures(features)
    setState({
      user: { ...data.user, features },
      isAuthenticated: true,
      isLoading: false,
    })
  }, [])

  const logout = useCallback(async () => {
    // Tell the backend to blacklist the refresh token + mark session inactive.
    // Fire-and-forget: even if the call fails, we still clear local state so
    // the user is logged out on this device.
    const refresh = getRefreshToken()
    if (refresh) {
      try {
        await authApi.logout(refresh)
      } catch {
        // Ignore — proceed with local logout
      }
    }
    clearTokens()
    clearUserFeatures()
    setState({
      user: null,
      isAuthenticated: false,
      isLoading: false,
    })
  }, [])

  const updateUser = useCallback((user: UserBasic) => {
    setState(prev => ({ ...prev, user }))
  }, [])

  return (
    <AuthContext.Provider
      value={{
        ...state,
        login,
        completeSignup,
        logout,
        updateUser,
        refreshProfile: fetchProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

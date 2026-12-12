import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api } from '../api'
import type { Profile } from '../types'

type ProfileContextValue = {
  profiles: Profile[]
  selectedProfile: Profile | null
  selectProfile: (profile: Profile) => void
  loading: boolean
  error: boolean
}

const ProfileContext = createContext<ProfileContextValue | null>(null)

export function ProfileProvider({ children }: { children: ReactNode }) {
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(() => {
    const value = localStorage.getItem('wisdom-profile')
    return value ? Number(value) : null
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)

  useEffect(() => {
    let cancelled = false
    let retryTimer: number | undefined
    const loadProfiles = () => {
      api<Profile[]>('/profiles/')
        .then((items) => {
          if (cancelled) return
          setProfiles(items)
          setSelectedId((current) => current ?? items.find((item) => item.profile_key === 'arben')?.id ?? items[0]?.id ?? null)
          setError(false)
          setLoading(false)
        })
        .catch(() => {
          if (cancelled) return
          setError(true)
          setLoading(false)
          retryTimer = window.setTimeout(loadProfiles, 3000)
        })
    }
    loadProfiles()
    return () => { cancelled = true; window.clearTimeout(retryTimer) }
  }, [])

  const selectedProfile = profiles.find((profile) => profile.id === selectedId) ?? profiles[0] ?? null
  const selectProfile = (profile: Profile) => {
    setSelectedId(profile.id)
    localStorage.setItem('wisdom-profile', String(profile.id))
  }
  const value = useMemo(() => ({ profiles, selectedProfile, selectProfile, loading, error }), [profiles, selectedProfile, loading, error])
  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>
}

export function useProfile() {
  const context = useContext(ProfileContext)
  if (!context) throw new Error('useProfile must be used inside ProfileProvider')
  return context
}


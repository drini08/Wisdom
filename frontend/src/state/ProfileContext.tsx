import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api } from '../api'
import type { Profile } from '../types'

type ProfileContextValue = {
  profiles: Profile[]
  selectedProfile: Profile | null
  selectProfile: (profile: Profile) => void
  loading: boolean
}

const ProfileContext = createContext<ProfileContextValue | null>(null)

export function ProfileProvider({ children }: { children: ReactNode }) {
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(() => {
    const value = localStorage.getItem('wisdom-profile')
    return value ? Number(value) : null
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api<Profile[]>('/profiles/')
      .then((items) => {
        setProfiles(items)
        if (!selectedId && items.length) setSelectedId(items.find((item) => item.profile_key === 'arben')?.id ?? items[0].id)
      })
      .finally(() => setLoading(false))
  }, [selectedId])

  const selectedProfile = profiles.find((profile) => profile.id === selectedId) ?? profiles[0] ?? null
  const selectProfile = (profile: Profile) => {
    setSelectedId(profile.id)
    localStorage.setItem('wisdom-profile', String(profile.id))
  }
  const value = useMemo(() => ({ profiles, selectedProfile, selectProfile, loading }), [profiles, selectedProfile, loading])
  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>
}

export function useProfile() {
  const context = useContext(ProfileContext)
  if (!context) throw new Error('useProfile must be used inside ProfileProvider')
  return context
}


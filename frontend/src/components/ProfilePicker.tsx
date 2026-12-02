import { Check, ChevronDown } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import { useProfile } from '../state/ProfileContext'

export function ProfilePicker({ labelled = false }: { labelled?: boolean }) {
  const { profiles, selectedProfile, selectProfile } = useProfile()
  const [open, setOpen] = useState(false)
  const menuId = useId()
  const root = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!open) return
    const closeOutside = (event: PointerEvent) => {
      if (!root.current?.contains(event.target as Node)) setOpen(false)
    }
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { setOpen(false); trigger.current?.focus() }
    }
    document.addEventListener('pointerdown', closeOutside)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOutside)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [open])

  return <div className={labelled ? 'profile-menu profile-menu-labelled' : 'profile-menu'} ref={root} onBlur={(event) => {
    if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false)
  }}>
    {labelled && <span className="profile-menu-label">Demonstration graduate</span>}
    <button className="profile-trigger" type="button" ref={trigger} aria-label={`Demonstration profile: ${selectedProfile?.name ?? 'Choose a profile'}`} aria-haspopup="listbox" aria-expanded={open} aria-controls={menuId} onClick={() => setOpen((current) => !current)}>
      <span>{selectedProfile?.name ?? 'Choose a profile'}</span><ChevronDown size={16} aria-hidden="true" />
    </button>
    {open && <div className="profile-options" id={menuId} role="listbox" aria-label="Demonstration profiles">
      {profiles.map((profile) => <button className="profile-option" type="button" role="option" aria-selected={profile.id === selectedProfile?.id} key={profile.id} onClick={() => { selectProfile(profile); setOpen(false); trigger.current?.focus() }}>
        <span>{profile.name}</span>{profile.id === selectedProfile?.id && <Check size={15} aria-hidden="true" />}
      </button>)}
    </div>}
  </div>
}

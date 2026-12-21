// Devoirs IA - Children Context
// Gestion liste enfants pour parent + mode enfant

import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import { Child, ChildWithStats, ChildForm } from '../types'
import { childrenApi } from '../services/api'
import { useAuth } from './AuthContext'

interface ChildrenContextType {
  children: ChildWithStats[]
  selectedChild: ChildWithStats | null
  loading: boolean
  fetchChildren: () => Promise<void>
  selectChild: (child: Child | null) => void
  createChild: (data: ChildForm) => Promise<ChildWithStats>
  updateChild: (id: string, data: Partial<ChildForm>) => Promise<ChildWithStats>
  deleteChild: (id: string) => Promise<void>
}

const ChildrenContext = createContext<ChildrenContextType | undefined>(undefined)

export function ChildrenProvider({ children }: { children: ReactNode }) {
  const [childrenList, setChildrenList] = useState<ChildWithStats[]>([])
  const [selectedChild, setSelectedChild] = useState<ChildWithStats | null>(null)
  const [loading, setLoading] = useState(false)

  const { isAuthenticated } = useAuth()

  const fetchChildren = async () => {
    if (!isAuthenticated) {
      setLoading(false)
      return
    }
    setLoading(true)
    try {
      const response = await childrenApi.list()
      setChildrenList(response.data)
      // Auto-select first child if none selected
      if (!selectedChild && response.data.length > 0) {
        setSelectedChild(response.data[0])
      }
    } catch (error) {
      console.error('Failed to fetch children:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchChildren()
  }, [isAuthenticated])

  const selectChild = (child: Child | null) => {
    setSelectedChild(child as ChildWithStats | null)
  }

  const createChild = async (data: ChildForm) => {
    const response = await childrenApi.create(data)
    await fetchChildren()
    return response.data
  }

  const updateChild = async (id: string, data: Partial<ChildForm>) => {
    const response = await childrenApi.update(id, data)
    await fetchChildren()
    return response.data
  }

  const deleteChild = async (id: string) => {
    await childrenApi.delete(id)
    await fetchChildren()
    if (selectedChild?.id === id) {
      setSelectedChild(null as ChildWithStats | null)
    }
  }

  return (
    <ChildrenContext.Provider
      value={{
        children: childrenList,
        selectedChild,
        loading,
        fetchChildren,
        selectChild,
        createChild,
        updateChild,
        deleteChild,
      }}
    >
      {children}
    </ChildrenContext.Provider>
  )
}

export function useChildren() {
  const context = useContext(ChildrenContext)
  if (!context) {
    throw new Error('useChildren must be used within ChildrenProvider')
  }
  return context
}

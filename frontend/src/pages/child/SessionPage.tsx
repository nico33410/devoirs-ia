// Devoirs IA - Child Session Page
// Interface de session active pour l'enfant (chat, photo, audio)
// Sous-composants : components/child/MessageBubble, components/child/InputTab
// Helpers : utils/fileValidation, utils/pedagogy

import { useState, useEffect, useCallback, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { interactionsApi, sessionsApi } from '../../services/api'
import { Interaction, Session } from '../../types'
import { Send, Mic, Camera, X, RotateCcw, MessageSquare } from 'lucide-react'
import { MessageBubble } from '../../components/child/MessageBubble'
import { InputTab } from '../../components/child/InputTab'
import { validateImageFile, validateAudioFile } from '../../utils/fileValidation'

export function ChildSessionPage() {
  const { childCode, sessionId } = useParams<{ childCode: string; sessionId: string }>()
  const navigate = useNavigate()

  const [session, setSession] = useState<Session | null>(null)
  const [interactions, setInteractions] = useState<Interaction[]>([])
  const [loading, setLoading] = useState(true)
  const [sending, setSending] = useState(false)
  const [message, setMessage] = useState('')
  const [recording, setRecording] = useState(false)
  const [mediaRecorder, setMediaRecorder] = useState<MediaRecorder | null>(null)
  const [showImagePreview, setShowImagePreview] = useState<string | null>(null)
  const [selectedImage, setSelectedImage] = useState<File | null>(null)
  const [imageError, setImageError] = useState<string | null>(null)
  const [audioError, setAudioError] = useState<string | null>(null)

  const messagesEndRef = useRef<HTMLDivElement>(null)
  const messagesContainerRef = useRef<HTMLDivElement>(null)

  // Load session and interactions
  const loadSession = useCallback(async () => {
    if (!sessionId) return
    try {
      const [sessionRes, interactionsRes] = await Promise.all([
        sessionsApi.get(sessionId),
        interactionsApi.list(sessionId),
      ])
      setSession(sessionRes.data)
      setInteractions(interactionsRes.data)
    } catch (error) {
      console.error('Failed to load session:', error)
    } finally {
      setLoading(false)
    }
  }, [sessionId])

  useEffect(() => {
    loadSession()
  }, [loadSession])

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [interactions])

  // Handle image file selection
  const handleImageSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      const error = validateImageFile(file)
      if (error) {
        setImageError(error)
        setSelectedImage(null)
        setShowImagePreview(null)
      } else {
        setImageError(null)
        setSelectedImage(file)
        setShowImagePreview(URL.createObjectURL(file))
      }
    }
  }

  // Handle audio file selection
  const handleAudioSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      const error = validateAudioFile(file)
      if (error) {
        setAudioError(error)
      } else {
        setAudioError(null)
        sendAudio(file)
      }
    }
  }

  // Send text message (or selected image)
  const handleSendMessage = async () => {
    if (!message.trim() || !sessionId || sending) return

    const userMessage = message.trim()
    const imageToSend = selectedImage
    const previewUrl = showImagePreview
    setMessage('')
    setSending(true)

    // Afficher le message de l'enfant immédiatement (UI optimiste).
    // Auparavant il n'était ajouté qu'APRÈS réception de la réponse IA :
    // en cas d'erreur/timeout le message envoyé « disparaissait » de l'UI
    // et ne réapparaissait qu'au refresh (désynchro front/back signalée
    // en UAT : le backend continue et enregistre la réponse réelle même
    // après l'abandon du frontend).
    setInteractions((prev) => [...prev, {
      id: crypto.randomUUID(),
      session_id: sessionId,
      type: imageToSend ? 'image' : 'text',
      source: 'child',
      input_text: userMessage,
      input_ref: imageToSend ? previewUrl : null,
      output_text: null,
      pedagogical_action: null,
      is_correct: null,
      created_at: new Date().toISOString(),
    } as Interaction])

    try {
      let response
      if (imageToSend) {
        // Send image
        response = await interactionsApi.image(sessionId, imageToSend)
        setSelectedImage(null)
        setShowImagePreview(null)
      } else {
        // Send text
        response = await interactionsApi.text({
          session_id: sessionId,
          message: userMessage,
        })
      }

      // Add AI response
      setInteractions((prev) => [...prev, {
        id: crypto.randomUUID(),
        session_id: sessionId,
        type: 'text',
        source: 'ai',
        input_text: null,
        input_ref: null,
        output_text: response.data.ai_response,
        pedagogical_action: response.data.pedagogical_action,
        is_correct: response.data.is_correct,
        created_at: new Date().toISOString(),
      } as Interaction])

      // Update session stats
      setSession((prev: Session | null) => prev ? {
        ...prev,
        total_interactions: prev.total_interactions + 2,
        correct_answers: prev.correct_answers + (response.data.is_correct ? 1 : 0),
        hints_given: prev.hints_given + (response.data.pedagogical_action === 'hint' ? 1 : 0),
        recitations_completed: prev.recitations_completed + (response.data.pedagogical_action === 'recitation' ? 1 : 0),
      } : null)
    } catch (error) {
      console.error('Failed to send message:', error)
      // Show error message
      setInteractions((prev) => [...prev, {
        id: crypto.randomUUID(),
        session_id: sessionId,
        type: 'text',
        source: 'ai',
        input_text: null,
        input_ref: null,
        output_text: 'Oups, j\'ai eu un problème. Essaie encore ! 😊',
        pedagogical_action: 'error',
        is_correct: null,
        created_at: new Date().toISOString(),
      } as Interaction])
    } finally {
      setSending(false)
    }
  }

  // Handle audio upload
  const sendAudio = async (file: File) => {
    if (!sessionId || sending) return

    const error = validateAudioFile(file)
    if (error) {
      setAudioError(error)
      return
    }

    setAudioError(null)
    setSending(true)

    try {
      // TODO Phase 3 : afficher la réponse STT dans le chat
      await interactionsApi.audio(sessionId, file)
    } catch (error) {
      console.error('Failed to send audio:', error)
    } finally {
      setSending(false)
    }
  }

  // Handle audio recording
  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream)
      const chunks: Blob[] = []

      recorder.ondataavailable = (e) => chunks.push(e.data)
      recorder.onstop = async () => {
        const blob = new Blob(chunks, { type: 'audio/webm' })
        const file = new File([blob], 'recording.webm', { type: 'audio/webm' })
        await sendAudio(file)
        stream.getTracks().forEach((t) => t.stop())
      }

      setMediaRecorder(recorder)
      recorder.start()
      setRecording(true)
    } catch (error) {
      console.error('Failed to start recording:', error)
    }
  }

  const stopRecording = () => {
    mediaRecorder?.stop()
    setRecording(false)
  }

  // Handle key press
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col h-screen items-center justify-center bg-gradient-to-b from-blue-50 to-purple-50">
        <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin"></div>
        <p className="mt-4 text-gray-600">Chargement de la session...</p>
      </div>
    )
  }

  if (!session) {
    return (
      <div className="flex flex-col h-screen items-center justify-center bg-gradient-to-b from-blue-50 to-purple-50">
        <p className="text-gray-600">Session introuvable</p>
        <button onClick={() => navigate(`/child/${childCode}`)} className="btn-primary mt-4">Retour</button>
      </div>
    )
  }

  const isSessionActive = session.status === 'active'

  return (
    <div className="flex flex-col h-screen bg-gradient-to-b from-blue-50 to-purple-50">
      {/* Session Header */}
      <header className="bg-white border-b border-gray-200 px-4 py-3 sticky top-0 z-40">
        <div className="max-w-md md:max-w-3xl lg:max-w-4xl xl:max-w-5xl 2xl:max-w-6xl mx-auto flex items-center justify-between">
          <button onClick={() => navigate(`/child/${childCode}`)} className="p-2 text-gray-500 hover:text-gray-700">
            <RotateCcw className="w-5 h-5" />
          </button>
          <div className="text-center">
            <p className="font-display font-bold text-lg text-gray-900">
              {session.topic || session.subject}
            </p>
            <p className="text-xs text-gray-500">
              {session.total_interactions} échanges • {session.correct_answers} bonnes réponses
            </p>
          </div>
          <span className={`badge ${isSessionActive ? 'badge-green' : 'badge-gray'}`}>
            {isSessionActive ? 'En cours' : 'Terminée'}
          </span>
        </div>
      </header>

      {/* Messages */}
      <main className="flex-1 overflow-y-auto p-4 max-w-md md:max-w-3xl lg:max-w-4xl xl:max-w-5xl 2xl:max-w-6xl mx-auto w-full pb-24 lg:pb-28" ref={messagesContainerRef}>
        <div className="space-y-4">
          {interactions.map((interaction) => (
            <MessageBubble key={interaction.id} interaction={interaction} />
          ))}

          {/* Loading indicator */}
          {sending && (
            <div className="flex justify-start">
              <div className="bg-gray-100 rounded-2xl p-4 max-w-[80%] animate-pulse">
                <div className="h-4 bg-gray-200 rounded w-3/4 mb-2"></div>
                <div className="h-4 bg-gray-200 rounded w-1/2"></div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </main>

      {/* Input Area */}
      {isSessionActive && (
        <div className="fixed bottom-0 left-0 right-0 max-w-md md:max-w-3xl lg:max-w-4xl xl:max-w-5xl 2xl:max-w-6xl mx-auto p-4 pb-6 safe-area-bottom bg-gradient-to-t from-blue-50 to-transparent">
          <div className="bg-white rounded-2xl border border-gray-200 p-3 shadow-lg">
            {/* Input tabs */}
            <div className="flex gap-1 mb-3">
              <InputTab label="Texte" icon={MessageSquare} active={!selectedImage && !recording} onClick={() => { setSelectedImage(null); setRecording(false); setImageError(null) }} />
              <InputTab label="Photo" icon={Camera} active={!!selectedImage} onClick={() => { setRecording(false); setImageError(null) }} />
              <InputTab label="Audio" icon={Mic} active={recording} onClick={recording ? stopRecording : startRecording} />
            </div>

            {/* Image preview */}
            {selectedImage && showImagePreview && (
              <div className="relative mb-3 rounded-xl overflow-hidden">
                <img src={showImagePreview} alt="Preview" className="w-full h-48 object-cover" />
                <button onClick={() => { setSelectedImage(null); setShowImagePreview(null); setImageError(null) }} className="absolute top-2 right-2 w-8 h-8 bg-black/50 text-white rounded-full flex items-center justify-center">
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}

            {/* Image error */}
            {imageError && (
              <div className="mb-3 p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
                {imageError}
              </div>
            )}

            {/* Audio error */}
            {audioError && (
              <div className="mb-3 p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
                {audioError}
              </div>
            )}

            {/* Text input */}
            {!selectedImage && !recording && (
              <div className="flex items-end gap-2">
                <textarea
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Écris ta question ou ta réponse..."
                  rows={1}
                  className="flex-1 px-4 py-3 border border-gray-200 rounded-xl text-base focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none bg-gray-50"
                  disabled={sending}
                />
                <button
                  onClick={handleSendMessage}
                  disabled={!message.trim() || sending}
                  className="p-3 bg-primary-600 text-white rounded-xl hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  <Send className="w-5 h-5" />
                </button>
              </div>
            )}

            {/* Recording UI */}
            {recording && (
              <div className="flex items-center justify-center gap-4 py-4">
                <div className="w-12 h-12 bg-red-100 rounded-full flex items-center justify-center animate-pulse">
                  <Mic className="w-6 h-6 text-red-600" />
                </div>
                <div>
                  <p className="font-medium text-red-600">Enregistrement en cours...</p>
                  <p className="text-sm text-gray-500">Appuie sur le micro pour arrêter</p>
                </div>
              </div>
            )}

            {/* Image input */}
            {selectedImage && !recording && (
              <div className="flex items-center justify-center gap-4 py-2">
                <p className="text-sm text-gray-600">Prêt à envoyer la photo</p>
                <button onClick={handleSendMessage} disabled={sending} className="btn-primary">
                  <Send className="w-5 h-5 mr-2" />
                  Envoyer
                </button>
              </div>
            )}

            {/* File inputs */}
            <input type="file" accept="image/*" capture="environment" onChange={handleImageSelect} className="hidden" id="image-input" />
            <input type="file" accept="audio/*" onChange={handleAudioSelect} className="hidden" id="audio-input" />
          </div>
        </div>
      )}
    </div>
  )
}
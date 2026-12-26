// Devoirs IA - Message Bubble (chat de la session enfant)

import { Interaction } from '../../types'
import { getActionEmoji, formatTime } from '../../utils/pedagogy'

interface MessageBubbleProps {
  interaction: Interaction
}

export function MessageBubble({ interaction }: MessageBubbleProps) {
  const isChild = interaction.source === 'child'
  const isAI = interaction.source === 'ai'

  if (!isChild && !isAI) return null

  return (
    <div className={`flex ${isChild ? 'justify-end' : 'justify-start'}`}>
      <div className={`max-w-[80%] ${isChild ? 'order-2' : 'order-1'}`}>
        {/* Avatar for AI */}
        {!isChild && (
          <div className="flex items-end gap-2 mb-1">
            <div className="w-7 h-7 rounded-full bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center text-white text-xs font-bold">
              🤖
            </div>
          </div>
        )}

        <div className={`relative ${isChild ? 'text-right' : 'text-left'}`}>
          <div
            className={`inline-block px-4 py-2.5 rounded-2xl ${
              isChild
                ? 'bg-primary-600 text-white rounded-tr-sm'
                : 'bg-white text-gray-900 rounded-tl-sm shadow-sm border border-gray-100'
            }`}
          >
            {interaction.input_text && (
              <p className="whitespace-pre-wrap">{interaction.input_text}</p>
            )}
            {interaction.output_text && (
              <p className="whitespace-pre-wrap">{interaction.output_text}</p>
            )}

            {/* Pedagogical action badge */}
            {interaction.pedagogical_action && (
              <div className="mt-1.5 flex items-center gap-1 text-xs opacity-70">
                <span>{getActionEmoji(interaction.pedagogical_action)}</span>
                <span className="font-medium capitalize">{interaction.pedagogical_action}</span>
                {interaction.is_correct !== null && (
                  <>
                    <span className="mx-1">|</span>
                    <span className={interaction.is_correct ? 'text-green-600' : 'text-red-600'}>
                      {interaction.is_correct ? '✅ Correct' : '❌ Essaie encore'}
                    </span>
                  </>
                )}
              </div>
            )}
          </div>

          <p className={`text-xs mt-1 ${isChild ? 'text-right' : ''} text-gray-400`}>
            {formatTime(interaction.created_at)}
          </p>
        </div>

        {/* Avatar for child */}
        {isChild && (
          <div className="flex items-end gap-2 mb-1 ml-auto">
            <div className="w-7 h-7 rounded-full bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center text-white text-xs font-bold">
              👦
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
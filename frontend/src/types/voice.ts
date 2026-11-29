export type VoiceSessionStatus = 'active' | 'ended' | 'interrupted' | 'failed'
export type VoiceMessageRole = 'user' | 'assistant' | 'system'

export type VoiceMessage = {
  id: string
  role: VoiceMessageRole
  content: string
  created_at: string
}

export type VoiceSession = {
  id: string
  business_id: string
  customer_id: string | null
  status: VoiceSessionStatus
  summary: string | null
  started_at: string
  ended_at: string | null
  created_at: string
  updated_at: string
  messages: VoiceMessage[]
}

export type VoiceSessionHistoryItem = Omit<VoiceSession, 'business_id' | 'updated_at' | 'messages'> & {
  human_handoff: boolean
}

export type VoiceTurn = {
  session_id: string
  status: VoiceSessionStatus
  user_message: VoiceMessage
  assistant_message: VoiceMessage
  human_handoff: boolean
}

export type VoiceAudioTurn = VoiceTurn & {
  transcript: string
  audio_base64: string | null
  audio_content_type: string | null
  speech_available: boolean
}

export type DaySchedule = {
  closed: boolean
  open: string | null
  close: string | null
}

export type BusinessProfile = {
  id: string
  name: string
  industry: string
  description: string | null
  contact_phone: string | null
  contact_email: string | null
  address: string | null
  timezone: string
  working_hours: Record<string, DaySchedule>
  plan?: 'free' | 'starter' | 'professional' | 'business'
}

export type ReceptionistSettings = {
  id: string
  name: string
  greeting_message: string
  language: string
  tone: string
  instructions: string
  is_available: boolean
}

export type Customer = {
  id: string
  name: string
  phone: string | null
  email: string | null
  notes: string | null
  created_at: string
  updated_at: string
}

export type AppointmentStatus = 'pending' | 'confirmed' | 'cancelled' | 'completed' | 'rescheduled'

export type Appointment = {
  id: string
  customer_id: string
  customer_name: string
  service: string
  starts_at: string
  ends_at: string
  status: AppointmentStatus
  notes: string | null
  created_at: string
  updated_at: string
}

export type FAQ = {
  id: string
  question: string
  answer: string
  created_at: string
  updated_at: string
}

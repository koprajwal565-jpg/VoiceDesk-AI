export type Business = {
  id: string
  name: string
  industry: string
}

export type User = {
  id: string
  email: string
  full_name: string
  business: Business | null
}

export type AuthResponse = {
  access_token: string
  token_type: 'bearer'
  user: User
}

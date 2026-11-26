import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY
export const authConfigured = Boolean(url && anonKey)
export const supabase = authConfigured ? createClient(url!, anonKey!) : null

export async function signIn(email: string, password: string) {
  if (!supabase) throw new Error('Authentication is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.')
  const { error } = await supabase.auth.signInWithPassword({ email, password })
  if (error) throw error
}

export async function register(name: string, email: string, password: string) {
  if (!supabase) throw new Error('Authentication is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.')
  const { data, error } = await supabase.auth.signUp({ email, password, options: { data: { display_name: name } } })
  if (error) throw error
  return data
}

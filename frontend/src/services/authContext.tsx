/* eslint-disable react-refresh/only-export-components */
import { createContext, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { authConfigured, supabase } from './auth'
const base=import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'
type Profile={email:string;role:string}; type State={ready:boolean;profile:Profile|null;logout:()=>Promise<void>}
const AuthContext=createContext<State>({ready:false,profile:null,logout:async()=>{}})
export function AuthProvider({children}:{children:ReactNode}){const [ready,setReady]=useState(!authConfigured);const[profile,setProfile]=useState<Profile|null>(null);const qc=useQueryClient();useEffect(()=>{const client=supabase;if(!client)return;let alive=true;const refresh=async()=>{const {data:{session}}=await client.auth.getSession();if(!session){if(alive){setProfile(null);setReady(true)}return}const response=await fetch(`${base}/auth/me`,{headers:{Authorization:`Bearer ${session.access_token}`}});if(alive){setProfile(response.ok?(await response.json()).data:null);setReady(true)}};void refresh();const {data:{subscription}}=client.auth.onAuthStateChange(()=>{qc.clear();void refresh()});return()=>{alive=false;subscription.unsubscribe()}},[qc]);const logout=async()=>{await supabase?.auth.signOut();qc.clear();setProfile(null)};return <AuthContext.Provider value={{ready,profile,logout}}>{children}</AuthContext.Provider>}
export const useAuth=()=>useContext(AuthContext)
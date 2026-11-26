import { apiRequest } from './api'
export type Overlay={asset_id:string;region_id:number;product:string;observation_date:string|null;url:string;geographic_bounds:[[number,number],[number,number]];legend:Record<string,string>;attribution:string}
const backend=import.meta.env.VITE_API_BASE_URL?.replace(/\/api\/v1\/?$/,'') ?? 'http://127.0.0.1:8000'
export const assetUrl=(url:string)=>new URL(url,backend).toString()
export const getOverlays=(region:number,product:string,year?:string,month?:string)=>apiRequest<Overlay[]>(`/surface-water/overlays?region_id=${region}&product=${product}${year?`&year=${year}`:''}${month?`&month=${Number(month)}`:''}`)

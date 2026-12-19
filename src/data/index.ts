import { rajgad } from './rajgad'
import { torna } from './torna'
export type * from './types'
export const forts = [rajgad, torna]
export const formatMB = (n: number) => `${(n / 1_000_000).toFixed(1)} MB`
export const digits = (n: number) => String(n).padStart(2, '0')

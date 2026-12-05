import {
  BriefcaseBusiness,
  Bus,
  Gamepad2,
  Gift,
  GraduationCap,
  HeartPulse,
  House,
  Lightbulb,
  type LucideIcon,
  PawPrint,
  PiggyBank,
  Plane,
  Shirt,
  ShoppingCart,
  Tag,
  Users,
  UtensilsCrossed,
} from 'lucide-react'

import type { components } from '../api/schema'

export type Color = components['schemas']['Color']
export type Icono = components['schemas']['Icono']

/** La paleta fija, en el orden en que se ofrece. El tono de cada uno vive en `index.css`. */
export const COLORES: { valor: Color; nombre: string }[] = [
  { valor: 'pizarra', nombre: 'Pizarra' },
  { valor: 'malva', nombre: 'Malva' },
  { valor: 'salvia', nombre: 'Salvia' },
  { valor: 'terracota', nombre: 'Terracota' },
  { valor: 'ocre', nombre: 'Ocre' },
  { valor: 'lavanda', nombre: 'Lavanda' },
  { valor: 'ciruela', nombre: 'Ciruela' },
  { valor: 'musgo', nombre: 'Musgo' },
  { valor: 'cielo', nombre: 'Cielo' },
  { valor: 'durazno', nombre: 'Durazno' },
  { valor: 'petroleo', nombre: 'Petróleo' },
  { valor: 'grafito', nombre: 'Grafito' },
]

export const ICONOS: { valor: Icono; nombre: string; Dibujo: LucideIcon }[] = [
  { valor: 'etiqueta', nombre: 'Etiqueta', Dibujo: Tag },
  { valor: 'comida', nombre: 'Comida', Dibujo: UtensilsCrossed },
  { valor: 'mercado', nombre: 'Mercado', Dibujo: ShoppingCart },
  { valor: 'transporte', nombre: 'Transporte', Dibujo: Bus },
  { valor: 'hogar', nombre: 'Hogar', Dibujo: House },
  { valor: 'servicios', nombre: 'Servicios', Dibujo: Lightbulb },
  { valor: 'salud', nombre: 'Salud', Dibujo: HeartPulse },
  { valor: 'educacion', nombre: 'Educación', Dibujo: GraduationCap },
  { valor: 'ocio', nombre: 'Ocio', Dibujo: Gamepad2 },
  { valor: 'ropa', nombre: 'Ropa', Dibujo: Shirt },
  { valor: 'regalos', nombre: 'Regalos', Dibujo: Gift },
  { valor: 'trabajo', nombre: 'Trabajo', Dibujo: BriefcaseBusiness },
  { valor: 'ahorro', nombre: 'Ahorro', Dibujo: PiggyBank },
  { valor: 'familia', nombre: 'Familia', Dibujo: Users },
  { valor: 'mascotas', nombre: 'Mascotas', Dibujo: PawPrint },
  { valor: 'viajes', nombre: 'Viajes', Dibujo: Plane },
]

/** El tono de un color de la paleta, ya resuelto para el tema activo. */
export function tonoDe(color: Color): string {
  return `var(--paleta-${color})`
}

/** El primer color que todavía no usa nadie, para que lo nuevo no se confunda con lo de antes. */
export function colorLibre(usados: Color[]): Color {
  return COLORES.find((c) => !usados.includes(c.valor))?.valor ?? COLORES[0].valor
}

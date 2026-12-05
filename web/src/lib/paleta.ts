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

/**
 * La paleta fija, en el orden en que se ofrece. El tono de cada uno vive en `index.css`.
 * Un `Record` y no una lista: si la API agrega un color, el typecheck pide su nombre.
 */
const NOMBRES_DE_COLOR: Record<Color, string> = {
  pizarra: 'Pizarra',
  malva: 'Malva',
  salvia: 'Salvia',
  terracota: 'Terracota',
  ocre: 'Ocre',
  lavanda: 'Lavanda',
  ciruela: 'Ciruela',
  musgo: 'Musgo',
  cielo: 'Cielo',
  durazno: 'Durazno',
  petroleo: 'Petróleo',
  grafito: 'Grafito',
}

const DIBUJOS: Record<Icono, { nombre: string; Dibujo: LucideIcon }> = {
  etiqueta: { nombre: 'Etiqueta', Dibujo: Tag },
  comida: { nombre: 'Comida', Dibujo: UtensilsCrossed },
  mercado: { nombre: 'Mercado', Dibujo: ShoppingCart },
  transporte: { nombre: 'Transporte', Dibujo: Bus },
  hogar: { nombre: 'Hogar', Dibujo: House },
  servicios: { nombre: 'Servicios', Dibujo: Lightbulb },
  salud: { nombre: 'Salud', Dibujo: HeartPulse },
  educacion: { nombre: 'Educación', Dibujo: GraduationCap },
  ocio: { nombre: 'Ocio', Dibujo: Gamepad2 },
  ropa: { nombre: 'Ropa', Dibujo: Shirt },
  regalos: { nombre: 'Regalos', Dibujo: Gift },
  trabajo: { nombre: 'Trabajo', Dibujo: BriefcaseBusiness },
  ahorro: { nombre: 'Ahorro', Dibujo: PiggyBank },
  familia: { nombre: 'Familia', Dibujo: Users },
  mascotas: { nombre: 'Mascotas', Dibujo: PawPrint },
  viajes: { nombre: 'Viajes', Dibujo: Plane },
}

export const COLORES = (Object.keys(NOMBRES_DE_COLOR) as Color[]).map((valor) => ({
  valor,
  nombre: NOMBRES_DE_COLOR[valor],
}))

export const ICONOS = (Object.keys(DIBUJOS) as Icono[]).map((valor) => ({
  valor,
  ...DIBUJOS[valor],
}))

/** El dibujo de lucide de un ícono. Uno que la app aún no conozca se ve como etiqueta. */
export function dibujoDe(icono: Icono): LucideIcon {
  return DIBUJOS[icono]?.Dibujo ?? Tag
}

/** El tono de un color de la paleta, ya resuelto para el tema activo. */
export function tonoDe(color: Color): string {
  return `var(--paleta-${color})`
}

/** El primer color que todavía no usa nadie, para que lo nuevo no se confunda con lo de antes. */
export function colorLibre(usados: Color[]): Color {
  return COLORES.find((c) => !usados.includes(c.valor))?.valor ?? COLORES[0].valor
}

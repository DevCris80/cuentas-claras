import {
  BriefcaseBusiness,
  Bus,
  CirclePlus,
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
  Store,
  Tag,
  TrendingUp,
  Users,
  UtensilsCrossed,
} from 'lucide-react'

import type { components } from '../api/schema'

/** El nombre de un color de la paleta, o uno propio en hex (`#a1b2c3`). */
export type Color = string
type ColorDePaleta =
  | 'pizarra'
  | 'malva'
  | 'salvia'
  | 'terracota'
  | 'ocre'
  | 'lavanda'
  | 'ciruela'
  | 'musgo'
  | 'cielo'
  | 'durazno'
  | 'petroleo'
  | 'grafito'
export type Icono = components['schemas']['Icono']

/** La paleta base, en el orden en que se ofrece. El tono de cada uno vive en `index.css`. */
const NOMBRES_DE_COLOR: Record<ColorDePaleta, string> = {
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
  extra: { nombre: 'Extra', Dibujo: CirclePlus },
  ventas: { nombre: 'Ventas', Dibujo: Store },
  inversiones: { nombre: 'Inversiones', Dibujo: TrendingUp },
}

export const COLORES = (Object.keys(NOMBRES_DE_COLOR) as ColorDePaleta[]).map((valor) => ({
  valor,
  nombre: NOMBRES_DE_COLOR[valor],
}))

/** Los íconos que se ofrecen para cada tipo de `Categoría`, en orden. */
export const ICONOS_DE: Record<components['schemas']['TipoDeCategoria'], Icono[]> = {
  gasto: [
    'etiqueta',
    'comida',
    'mercado',
    'transporte',
    'hogar',
    'servicios',
    'salud',
    'educacion',
    'ocio',
    'ropa',
    'regalos',
    'familia',
    'mascotas',
    'viajes',
  ],
  ingreso: [
    'etiqueta',
    'trabajo',
    'extra',
    'ventas',
    'inversiones',
    'ahorro',
    'regalos',
    'familia',
  ],
}

export function nombreDeIcono(icono: Icono): string {
  return DIBUJOS[icono]?.nombre ?? 'Etiqueta'
}

/** El dibujo de lucide de un ícono. Uno que la app aún no conozca se ve como etiqueta. */
export function dibujoDe(icono: Icono): LucideIcon {
  return DIBUJOS[icono]?.Dibujo ?? Tag
}

/** El tono de un color, ya resuelto para el tema activo. */
export function tonoDe(color: Color): string {
  // A un color propio se le conserva el matiz y se le ajusta la luminosidad al tema.
  if (color.startsWith('#')) {
    return `oklch(from ${color} clamp(var(--luz-min), l, var(--luz-max)) c h)`
  }
  return `var(--paleta-${color})`
}

/** El primer color que todavía no usa nadie, para que lo nuevo no se confunda con lo de antes. */
export function colorLibre(usados: Color[]): Color {
  return COLORES.find((c) => !usados.includes(c.valor))?.valor ?? COLORES[0].valor
}

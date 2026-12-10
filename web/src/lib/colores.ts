/** Colores propios: se eligen por matiz (0–360) e intensidad (0–100) y se guardan en hex. */

// La luz es fija: `tonoDe` la ajusta al tema.
const LUZ = 0.45

export function hexDeMatiz(matiz: number, intensidad: number): string {
  const a = (intensidad / 100) * Math.min(LUZ, 1 - LUZ)
  const canal = (n: number) => {
    const k = (n + matiz / 30) % 12
    const valor = LUZ - a * Math.max(-1, Math.min(k - 3, 9 - k, 1))
    return Math.round(valor * 255)
      .toString(16)
      .padStart(2, '0')
  }
  return `#${canal(0)}${canal(8)}${canal(4)}`
}

/** El matiz y la intensidad de un `#a1b2c3`, para abrir el selector en el color actual. */
export function matizDeHex(hex: string): { matiz: number; intensidad: number } {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
  const max = Math.max(r, g, b)
  const rango = max - Math.min(r, g, b)
  if (rango === 0) return { matiz: 0, intensidad: 0 }
  const sexto =
    max === r ? (g - b) / rango : max === g ? (b - r) / rango + 2 : (r - g) / rango + 4
  const luz = max - rango / 2
  return {
    matiz: Math.round((sexto * 60 + 360) % 360),
    intensidad: Math.round((rango / (1 - Math.abs(2 * luz - 1))) * 100),
  }
}

/** Lo que se escribe (`#a1b2c3`, `abc`, `rgb(161, 178, 195)`) como `#a1b2c3`, o `null`. */
export function hexDeCodigo(texto: string): string | null {
  const limpio = texto.trim().toLowerCase()
  const hex = limpio.match(/^#?([0-9a-f]{6}|[0-9a-f]{3})$/)?.[1]
  if (hex) return `#${hex.length === 3 ? hex.replace(/./g, '$&$&') : hex}`
  const rgb = limpio.match(/^(?:rgb\()?\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})\s*\)?$/)
  const canales = rgb?.slice(1).map(Number)
  if (!canales || canales.some((c) => c > 255)) return null
  return `#${canales.map((c) => c.toString(16).padStart(2, '0')).join('')}`
}

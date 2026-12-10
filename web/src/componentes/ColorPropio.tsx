import { useId, useState } from 'react'

import { hexDeCodigo, hexDeMatiz, matizDeHex } from '../lib/colores'
import { type Color, tonoDe } from '../lib/paleta'
import { Button } from './ui/button'
import { Input } from './ui/input'
import { Label } from './ui/label'
import { ToggleGroup, ToggleGroupItem } from './ui/toggle-group'

const MATICES = [0, 60, 120, 180, 240, 300, 360]
const CANALES = ['R', 'G', 'B']

type Formato = 'hex' | 'rgb'

/** Un `#a1b2c3` como se edita en cada formato: igual, o `161,178,195`. */
function escrito(hex: string, formato: Formato): string {
  if (formato === 'hex') return hex
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(',')
}

const BARRA =
  'h-9 w-full cursor-pointer appearance-none rounded-full outline-none focus-visible:ring-2 focus-visible:ring-acento/40 ' +
  '[&::-webkit-slider-thumb]:h-11 [&::-webkit-slider-thumb]:w-2 [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:rounded-full [&::-webkit-slider-thumb]:border [&::-webkit-slider-thumb]:border-tarjeta [&::-webkit-slider-thumb]:bg-texto ' +
  '[&::-moz-range-thumb]:h-11 [&::-moz-range-thumb]:w-2 [&::-moz-range-thumb]:rounded-full [&::-moz-range-thumb]:border [&::-moz-range-thumb]:border-tarjeta [&::-moz-range-thumb]:bg-texto'

/** El color actual en hex; los de la paleta se leen de su variable del tema. */
function enHex(color: Color): string {
  if (color.startsWith('#')) return color
  return getComputedStyle(document.documentElement).getPropertyValue(`--paleta-${color}`).trim()
}

/** Arma un color propio con dos barras o escribiendo su código, igual en todos los dispositivos. */
export function ColorPropio(props: { inicial: Color; onElegir: (color: string) => void }) {
  const id = useId()
  const [{ matiz, intensidad, codigo }, setValores] = useState(() => {
    const hex = enHex(props.inicial)
    return { ...matizDeHex(hex), codigo: hex }
  })
  const [formato, setFormato] = useState<Formato>('hex')
  // `null` mientras lo escrito no sea un código completo.
  const hex = hexDeCodigo(codigo)
  const muestra = hex ?? hexDeMatiz(matiz, intensidad)
  const mover = (matiz: number, intensidad: number) =>
    setValores({ matiz, intensidad, codigo: escrito(hexDeMatiz(matiz, intensidad), formato) })
  function escribir(codigo: string) {
    const completo = hexDeCodigo(codigo)
    setValores({ ...(completo ? matizDeHex(completo) : { matiz, intensidad }), codigo })
  }
  const canales = codigo.split(',')
  const degradado = (colores: string[]) => ({
    backgroundImage: `linear-gradient(to right, ${colores.join(', ')})`,
  })

  return (
    // `data-vaul-no-drag`: deslizar una barra no debe arrastrar el drawer.
    <div className="space-y-5" data-vaul-no-drag>
      <div
        aria-hidden="true"
        className="mx-auto size-16 rounded-full"
        style={{ backgroundColor: tonoDe(muestra) }}
      />
      <div className="space-y-2">
        <Label htmlFor={`${id}-matiz`}>Color</Label>
        <input
          id={`${id}-matiz`}
          type="range"
          min={0}
          max={360}
          value={matiz}
          className={BARRA}
          style={degradado(MATICES.map((m) => hexDeMatiz(m, 70)))}
          // Desde un gris, mover el color sin intensidad no se vería.
          onChange={(e) => mover(Number(e.target.value), intensidad || 60)}
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor={`${id}-intensidad`}>Intensidad</Label>
        <input
          id={`${id}-intensidad`}
          type="range"
          min={0}
          max={100}
          value={intensidad}
          className={BARRA}
          style={degradado([hexDeMatiz(matiz, 0), hexDeMatiz(matiz, 100)])}
          onChange={(e) => mover(matiz, Number(e.target.value))}
        />
      </div>
      <div className="space-y-2">
        <ToggleGroup
          type="single"
          value={formato}
          aria-label="Formato del código"
          className="grid w-full grid-cols-2"
          onValueChange={(valor) => {
            if (!valor) return
            setFormato(valor as Formato)
            setValores({ matiz, intensidad, codigo: escrito(muestra, valor as Formato) })
          }}
        >
          <ToggleGroupItem value="hex">Hexadecimal</ToggleGroupItem>
          <ToggleGroupItem value="rgb">RGB</ToggleGroupItem>
        </ToggleGroup>
        {formato === 'hex' ? (
          <div className="relative">
            <span
              aria-hidden="true"
              className="absolute top-1/2 left-3 -translate-y-1/2 text-secundario"
            >
              #
            </span>
            <Input
              aria-label="Código hexadecimal"
              className="pl-7"
              value={codigo.slice(1)}
              autoCapitalize="none"
              spellCheck={false}
              aria-invalid={!hex}
              // Al pegar un código con «#», no se repite.
              onChange={(e) => escribir(`#${e.target.value.replace(/[^0-9a-f]/gi, '').slice(0, 6)}`)}
            />
          </div>
        ) : (
          <div className="grid grid-cols-3 gap-3">
            {CANALES.map((canal, n) => (
              <div key={canal} className="min-w-0">
                <Label htmlFor={`${id}-${canal}`}>{canal}</Label>
                <Input
                  id={`${id}-${canal}`}
                  inputMode="numeric"
                  value={canales[n] ?? ''}
                  aria-invalid={!hex}
                  onChange={(e) => {
                    const valor = e.target.value.replace(/\D/g, '').slice(0, 3)
                    escribir(CANALES.map((_, i) => (i === n ? valor : canales[i])).join(','))
                  }}
                />
              </div>
            ))}
          </div>
        )}
        {!hex && (
          <p className="text-sm text-gasto" role="alert">
            {formato === 'hex'
              ? 'Son 6 caracteres: números del 0 al 9 y letras de la A a la F.'
              : 'Cada campo va de 0 a 255.'}
          </p>
        )}
      </div>
      <Button
        type="button"
        className="w-full"
        disabled={!hex}
        onClick={() => hex && props.onElegir(hex)}
      >
        Usar este color
      </Button>
    </div>
  )
}

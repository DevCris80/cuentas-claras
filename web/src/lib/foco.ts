/**
 * Lleva el foco al contenido de la pantalla (el `<main>`, con `tabIndex={-1}`) cuando lo
 * que lo tenía ya no existe: así el teclado y el lector de pantalla siguen en la pantalla
 * y no vuelven al principio del documento.
 */
export function enfocarContenido() {
  document.querySelector<HTMLElement>('main')?.focus({ preventScroll: true })
}

/**
 * Si desaparece del contenido lo que tenía el foco (la fila que se acaba de eliminar, el
 * botón de un estado vacío), el foco vuelve al contenido en vez de perderse en `<body>`.
 * Se usa como `ref` del `<main>`: devuelve con qué dejar de vigilar.
 */
export function vigilarFoco(contenido: HTMLElement | null) {
  if (!contenido) return
  let ultimo: Element | null = null
  const alEnfocar = (evento: FocusEvent) => {
    ultimo = evento.target as Element
  }
  const observador = new MutationObserver(() => {
    if (ultimo && !ultimo.isConnected && document.activeElement === document.body) {
      ultimo = null
      enfocarContenido()
    }
  })
  contenido.addEventListener('focusin', alEnfocar)
  observador.observe(contenido, { childList: true, subtree: true })
  return () => {
    contenido.removeEventListener('focusin', alEnfocar)
    observador.disconnect()
  }
}

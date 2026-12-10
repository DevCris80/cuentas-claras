import { CircleAlert, CircleCheck, TriangleAlert } from 'lucide-react'

/** Cada estado lleva texto e ícono además del color. */
export const ESTADOS = {
  bien: { texto: 'Vas bien', Icono: CircleCheck, color: 'text-ingreso', barra: 'bg-ingreso' },
  cerca: {
    texto: 'Cerca del límite',
    Icono: TriangleAlert,
    color: 'text-(--paleta-ocre)',
    barra: 'bg-(--paleta-ocre)',
  },
  excedido: { texto: 'Excedido', Icono: CircleAlert, color: 'text-gasto', barra: 'bg-gasto' },
}

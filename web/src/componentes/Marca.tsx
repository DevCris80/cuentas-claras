/** Marca de Cuentas Claras: una «C» con su punto, dibujada a mano. */
export function Marca({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 512 512"
      className={className}
      aria-hidden="true"
      focusable="false"
    >
      <rect width="512" height="512" rx="128" className="fill-marca-fondo" />
      <path
        d="M312 136a132 132 0 1 0 0 240"
        className="fill-none stroke-marca-tinta"
        strokeWidth="54"
        strokeLinecap="round"
      />
      <circle cx="372" cy="256" r="22" className="fill-marca-punto" />
    </svg>
  )
}

// The phone's profile picture: a drawn fly (fiction, as the profiles are; round-9 design). Not anatomy data.
export default function DrawnFly({ size = 150 }: { size?: number }) {
  return (
    <svg viewBox="0 0 200 200" width={size} height={size} role="img" aria-label="drawing of a fly">
      <g transform="translate(100,104)">
        <ellipse cx="-34" cy="6" rx="40" ry="17" transform="rotate(-28)" fill="#eef3f7" fillOpacity=".6" stroke="#9aa9b8" strokeWidth="1.2" />
        <ellipse cx="34" cy="6" rx="40" ry="17" transform="rotate(28)" fill="#eef3f7" fillOpacity=".6" stroke="#9aa9b8" strokeWidth="1.2" />
        <g stroke="#3a2a22" strokeWidth="2.2" fill="none" strokeLinecap="round">
          <path d="M-10 -8 L-34 -30 L-42 -46" /><path d="M10 -8 L34 -30 L42 -46" />
          <path d="M-12 2 L-40 4 L-56 14" /><path d="M12 2 L40 4 L56 14" />
          <path d="M-10 12 L-30 34 L-36 52" /><path d="M10 12 L30 34 L36 52" />
        </g>
        <ellipse cx="0" cy="44" rx="20" ry="32" fill="#c99a63" />
        <path d="M-19 36 Q0 41 19 36 M-17 50 Q0 55 17 50 M-13 63 Q0 67 13 63" stroke="#5b3a22" strokeWidth="5" fill="none" />
        <ellipse cx="0" cy="2" rx="21" ry="20" fill="#b8874f" />
        <path d="M-6 -12 L-6 14 M6 -12 L6 14" stroke="#8b6338" strokeWidth="2" />
        <ellipse cx="0" cy="-27" rx="19" ry="14" fill="#c08f57" />
        <ellipse cx="-14" cy="-29" rx="9" ry="11" fill="#b3261e" /><ellipse cx="14" cy="-29" rx="9" ry="11" fill="#b3261e" />
        <ellipse cx="-16" cy="-32" rx="2.5" ry="3" fill="#fff" fillOpacity=".45" />
        <ellipse cx="12" cy="-32" rx="2.5" ry="3" fill="#fff" fillOpacity=".45" />
        <path d="M-4 -40 L-8 -50 M4 -40 L8 -50" stroke="#3a2a22" strokeWidth="2" />
      </g>
    </svg>
  )
}

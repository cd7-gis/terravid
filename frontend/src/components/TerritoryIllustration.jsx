export default function TerritoryIllustration() {
  return <svg className="territory-illustration" viewBox="0 0 360 180" role="img" aria-label="Ilustración de una parcela agrícola observada desde el territorio" focusable="false">
    <path d="M8 140 C76 102 104 116 158 86 C214 55 272 74 352 28 V180 H8Z" fill="#dfeee5" />
    <path d="M8 154 C82 118 118 140 173 104 C228 68 290 92 352 48" fill="none" stroke="#1e8e78" strokeWidth="4" opacity=".8" />
    <path d="M22 174 C80 133 116 160 174 124 C226 91 285 112 345 73" fill="none" stroke="#a97850" strokeWidth="3" opacity=".75" />
    <path d="M248 28 l18 -10 18 10 -18 10Z" fill="#0f2438" /><path d="M266 28v24M254 34l-13 14M278 34l13 14" stroke="#0f2438" strokeWidth="3" fill="none" />
    <circle cx="266" cy="28" r="5" fill="#1e8e78" />
    <path d="M100 142 c-2 -26 0 -43 12 -59M112 113 c-17 -3 -24 -13 -25 -25 14 0 25 6 27 18M110 101 c9 -14 19 -18 31 -17 -3 14 -13 22 -29 23" fill="none" stroke="#163b2c" strokeWidth="4" strokeLinecap="round" />
    <circle cx="112" cy="142" r="4" fill="#a97850" />
  </svg>;
}

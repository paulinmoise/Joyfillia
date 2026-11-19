// Mascot artwork drawn in Paper (character sheet, version 1). Every drawing uses
// the same 120 x 128 box. `p` is a per-instance prefix so gradient and filter
// ids never collide when the same mascot appears twice on a page.
//
// Eyes drawn open are grouped as `mascot-eyes`, so they can blink (mascot.css).
// Stella's are behind glasses and Teta's and Mutoni's are drawn shut: those are grouped as
// `mascot-face`. Both kinds move when a mascot looks down or around.
//
// FULL carries the ground shadow, rim light and prop shading and is for 60px
// and up. SMALL drops them and draws the props in solid ink, for the sidebar,
// lists and chips.
import type { ReactNode } from 'react'

import type { MascotName } from './names'

type Art = (p: string) => ReactNode

export const FULL: Record<MascotName, Art> = {
  stella: p => (
    <>
      <defs><radialGradient cx="46" cy="44" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFF1EA" /><stop offset="0.2" stopColor="#FFB094" /><stop offset="0.5" stopColor="#FF6A3D" /><stop offset="0.8" stopColor="#D83A12" /><stop offset="1" stopColor="#A82A06" /></radialGradient><filter height="400%" id={p + '1'} width="180%" x="-40%" y="-150%"><feGaussianBlur stdDeviation="3" /></filter><filter height="260%" id={p + '2'} width="180%" x="-40%" y="-80%"><feGaussianBlur stdDeviation="1" /></filter><filter height="200%" id={p + '3'} width="200%" x="-50%" y="-50%"><feGaussianBlur stdDeviation="5" /></filter><filter height="140%" id={p + '4'} width="140%" x="-20%" y="-20%"><feGaussianBlur stdDeviation="0.35" /></filter><linearGradient id={p + '5'} x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#FFFFFF" stopOpacity="0.55" /></linearGradient><linearGradient id={p + '6'} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#565068" /><stop offset="0.45" stopColor="#211D2B" /><stop offset="1" stopColor="#0B0910" /></linearGradient></defs>
      <ellipse cx="60" cy="121" fill="#FF5A28" filter={`url(#${p}1)`} opacity={0.45} rx="46" ry="6" />
      <ellipse cx="60" cy="119.5" fill="#4A1000" filter={`url(#${p}2)`} opacity={0.32} rx="30" ry="3" />
      <ellipse cx="70" cy="120.5" fill="#FFD8C8" filter={`url(#${p}2)`} opacity={0.8} rx="14" ry="1.8" />
      <circle cx="21" cy="80" fill={`url(#${p}0)`} r="9" />
      <circle cx="99" cy="80" fill={`url(#${p}0)`} r="9" />
      <path d="M60,10 C68,10 74,17 80,30 L104,84 C112,102 100,114 82,114 L38,114 C20,114 8,102 16,84 L40,30 C46,17 52,10 60,10 Z" fill={`url(#${p}0)`} />
      <path d="M60,10 C68,10 74,17 80,30 L104,84 C112,102 100,114 82,114 L38,114 C20,114 8,102 16,84 L40,30 C46,17 52,10 60,10 Z" fill="none" filter={`url(#${p}2)`} opacity={0.55} stroke="#FFD8C8" strokeWidth="3" />
      <ellipse cx="62" cy="99" fill="#FFF1EA" filter={`url(#${p}3)`} opacity={0.5} rx="30" ry="11" />
      <path d="M106,92 C107,103 98,110.5 84,111.5" fill="none" filter={`url(#${p}4)`} opacity={0.8} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="2" />
      <path d="M21,76 L35,45" fill="none" filter={`url(#${p}4)`} opacity={0.5} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.2" />
      <path d="M45,35 C47,27 52,20 58,18 C55,23.5 52.5,30.5 51.5,39 C48,39.5 45.5,38 45,35 Z" fill={`url(#${p}5)`} filter={`url(#${p}4)`} />
      <circle cx="62" cy="15.5" fill="#FFFFFF" opacity={0.9} r="1.6" />
      <ellipse cx="18" cy="77" fill="#FFFFFF" opacity={0.8} rx="1.6" ry="2.4" />
      <g className="mascot-face">
        <rect fill="#4A1000" filter={`url(#${p}2)`} height="16" opacity={0.3} rx="8" width="25" x="34.4" y="66.6" />
        <rect fill="#4A1000" filter={`url(#${p}2)`} height="16" opacity={0.3} rx="8" width="25" x="63.4" y="66.6" />
        <rect fill={`url(#${p}6)`} height="16" rx="8" width="25" x="33" y="64" />
        <rect fill={`url(#${p}6)`} height="16" rx="8" width="25" x="62" y="64" />
        <path d="M57,70 Q60,67.4 63,70" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
        <path d="M38,75 L44,68 M42.5,76 L46,72" fill="none" opacity={0.6} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.3" />
        <path d="M67,75 L73,68 M71.5,76 L75,72" fill="none" opacity={0.6} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.3" />
        <path d="M38,65.4 Q45.5,64 53,65.4" fill="none" opacity={0.45} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="0.9" />
        <path d="M67,65.4 Q74.5,64 82,65.4" fill="none" opacity={0.45} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="0.9" />
      </g>
    </>
  ),
  frank: p => (
    <>
      <defs><radialGradient cx="44" cy="34" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#EAF4FF" /><stop offset="0.2" stopColor="#8CC0FF" /><stop offset="0.5" stopColor="#3D8BFF" /><stop offset="0.8" stopColor="#1A55E0" /><stop offset="1" stopColor="#0F3CB4" /></radialGradient><filter height="400%" id={p + '1'} width="180%" x="-40%" y="-150%"><feGaussianBlur stdDeviation="3" /></filter><filter height="260%" id={p + '2'} width="180%" x="-40%" y="-80%"><feGaussianBlur stdDeviation="1" /></filter><filter height="200%" id={p + '3'} width="200%" x="-50%" y="-50%"><feGaussianBlur stdDeviation="5" /></filter><filter height="140%" id={p + '4'} width="140%" x="-20%" y="-20%"><feGaussianBlur stdDeviation="0.35" /></filter><linearGradient id={p + '5'} x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#FFFFFF" stopOpacity="0.55" /></linearGradient></defs>
      <ellipse cx="60" cy="120" fill="#2F7BFF" filter={`url(#${p}1)`} opacity={0.45} rx="34" ry="6.5" />
      <ellipse cx="60" cy="118.5" fill="#06165A" filter={`url(#${p}2)`} opacity={0.32} rx="20" ry="3" />
      <ellipse cx="67" cy="119.5" fill="#CFE4FF" filter={`url(#${p}2)`} opacity={0.8} rx="10" ry="1.8" />
      <circle cx="27" cy="64" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="93" cy="64" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="52" cy="12" fill={`url(#${p}0)`} r="7.5" />
      <circle cx="66" cy="9" fill={`url(#${p}0)`} r="6.5" />
      <rect fill={`url(#${p}0)`} height="98" rx="33" width="66" x="27" y="14" />
      <rect fill="none" filter={`url(#${p}2)`} height="98" opacity={0.55} rx="33" stroke="#CFE4FF" strokeWidth="3" width="66" x="27" y="14" />
      <ellipse cx="62" cy="96" fill="#EAF4FF" filter={`url(#${p}3)`} opacity={0.5} rx="20" ry="12" />
      <path d="M90.5,84 C90,98 82,108 69,110.5" fill="none" filter={`url(#${p}4)`} opacity={0.8} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="2" />
      <path d="M29.5,60 C29.5,50 30,42 33,35" fill="none" filter={`url(#${p}4)`} opacity={0.5} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.2" />
      <path d="M36,30 C39,23 46,19.5 52,21 C47.5,25 44,31 42.5,39 C38.5,38 36,35 36,30 Z" fill={`url(#${p}5)`} filter={`url(#${p}4)`} />
      <circle cx="56.5" cy="20.5" fill="#FFFFFF" opacity={0.9} r="1.6" />
      <circle cx="49.5" cy="8.5" fill="#FFFFFF" opacity={0.85} r="1.5" />
      <ellipse cx="24" cy="61" fill="#FFFFFF" opacity={0.8} rx="1.6" ry="2.4" />
      <ellipse cx="49" cy="58.6" fill="#06165A" filter={`url(#${p}2)`} opacity={0.35} rx="10" ry="9.6" />
      <ellipse cx="73" cy="58.6" fill="#06165A" filter={`url(#${p}2)`} opacity={0.35} rx="10" ry="9.6" />
      <g className="mascot-eyes">
        <circle cx="48" cy="56" fill="#FFFFFF" r="9.5" />
        <circle cx="72" cy="56" fill="#FFFFFF" r="9.5" />
        <path d="M40,60 A9.5,9.5 0 0 0 56,60" fill="none" opacity={0.7} stroke="#B8D4F5" strokeLinecap="round" strokeWidth="1.6" />
        <path d="M64,60 A9.5,9.5 0 0 0 80,60" fill="none" opacity={0.7} stroke="#B8D4F5" strokeLinecap="round" strokeWidth="1.6" />
        <circle cx="49.5" cy="54.5" fill="#17141F" r="4.4" />
        <circle cx="73.5" cy="54.5" fill="#17141F" r="4.4" />
        <circle cx="51.1" cy="52.9" fill="#FFFFFF" r="1.5" />
        <circle cx="75.1" cy="52.9" fill="#FFFFFF" r="1.5" />
        <circle cx="48" cy="56.4" fill="#FFFFFF" opacity={0.7} r="0.7" />
        <circle cx="72" cy="56.4" fill="#FFFFFF" opacity={0.7} r="0.7" />
      </g>
    </>
  ),
  shema: p => (
    <>
      <defs><radialGradient cx="40" cy="42" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#F6FFE0" /><stop offset="0.2" stopColor="#CFF57A" /><stop offset="0.5" stopColor="#9BE532" /><stop offset="0.8" stopColor="#5FB010" /><stop offset="1" stopColor="#3F8A00" /></radialGradient><filter height="400%" id={p + '1'} width="180%" x="-40%" y="-150%"><feGaussianBlur stdDeviation="3" /></filter><filter height="260%" id={p + '2'} width="180%" x="-40%" y="-80%"><feGaussianBlur stdDeviation="1" /></filter><filter height="200%" id={p + '3'} width="200%" x="-50%" y="-50%"><feGaussianBlur stdDeviation="5" /></filter><filter height="140%" id={p + '4'} width="140%" x="-20%" y="-20%"><feGaussianBlur stdDeviation="0.35" /></filter><linearGradient id={p + '5'} x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#FFFFFF" stopOpacity="0.55" /></linearGradient><linearGradient id={p + '6'} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#565068" /><stop offset="0.45" stopColor="#211D2B" /><stop offset="1" stopColor="#0B0910" /></linearGradient></defs>
      <ellipse cx="60" cy="120" fill="#7ED321" filter={`url(#${p}1)`} opacity={0.45} rx="42" ry="6.5" />
      <ellipse cx="60" cy="118.5" fill="#1F3A00" filter={`url(#${p}2)`} opacity={0.32} rx="26" ry="3" />
      <ellipse cx="69" cy="119.5" fill="#E6FBB0" filter={`url(#${p}2)`} opacity={0.8} rx="12" ry="1.8" />
      <circle cx="17" cy="68" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="103" cy="68" fill={`url(#${p}0)`} r="9.5" />
      <path d="M47,32 C49,19 55,13 60,13 C65,13 71,19 73,32 Z" fill={`url(#${p}0)`} />
      <rect fill={`url(#${p}0)`} height="88" rx="32" width="86" x="17" y="24" />
      <rect fill="none" filter={`url(#${p}2)`} height="88" opacity={0.6} rx="32" stroke="#E6FBB0" strokeWidth="3" width="86" x="17" y="24" />
      <ellipse cx="62" cy="97" fill="#F6FFE0" filter={`url(#${p}3)`} opacity={0.5} rx="28" ry="12" />
      <path d="M100.5,84 C100,100 92,109 78,110.5" fill="none" filter={`url(#${p}4)`} opacity={0.8} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="2" />
      <path d="M19.5,66 C19.5,56 20,48 23,42" fill="none" filter={`url(#${p}4)`} opacity={0.5} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.2" />
      <path d="M27,40 C30,33 38,29.5 46,31 C40,35 36,41 34.5,49 C30,48 27,45 27,40 Z" fill={`url(#${p}5)`} filter={`url(#${p}4)`} />
      <circle cx="51.5" cy="30.5" fill="#FFFFFF" opacity={0.9} r="1.7" />
      <ellipse cx="57.5" cy="16.5" fill="#FFFFFF" opacity={0.85} rx="2.2" ry="1.3" transform="rotate(-30 57.5 16.5)" />
      <ellipse cx="14" cy="65" fill="#FFFFFF" opacity={0.8} rx="1.6" ry="2.4" />
      <circle cx="75.4" cy="63.6" fill="none" filter={`url(#${p}2)`} opacity={0.3} r="10.5" stroke="#1F3A00" strokeWidth="3.2" />
      <g className="mascot-eyes">
        <circle cx="46" cy="62" fill="#17141F" r="3.3" />
        <circle cx="47.1" cy="60.8" fill="#FFFFFF" r="1" />
      </g>
      <circle cx="74" cy="61" fill="#FFFFFF61" r="10.5" stroke={`url(#${p}6)`} strokeWidth="3.3" />
      <path d="M66.2,56 A9.6,9.6 0 0 1 73.5,51.2" fill="none" opacity={0.95} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.3" />
      <path d="M76.5,55.5 L79.5,58.5 M78.4,54.6 L80.4,56.6" fill="none" opacity={0.7} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="0.9" />
      <g className="mascot-eyes">
        <circle cx="74" cy="62" fill="#17141F" r="3.1" />
        <circle cx="75.1" cy="60.8" fill="#FFFFFF" r="1.05" />
      </g>
      <path d="M84,65 C90,76 90,92 86,104" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="1.5" />
      <circle cx="86" cy="104.5" fill="#211D2B" r="1.8" />
      <path d="M61,86 C56,81 47,83 44,90 C50,88 56,92 61,86 C66,92 72,88 78,90 C75,83 66,81 61,86 Z" fill="#1F3A00" filter={`url(#${p}2)`} opacity={0.3} />
      <path d="M60,84 C55,79 46,81 43,88 C49,86 55,90 60,84 C65,90 71,86 77,88 C74,81 65,79 60,84 Z" fill={`url(#${p}6)`} />
      <path d="M46.5,84.6 Q51,82 55.5,83.4" fill="none" opacity={0.5} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="0.9" />
    </>
  ),
  teta: p => (
    <>
      <defs><radialGradient cx="38" cy="58" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFEDFD" /><stop offset="0.2" stopColor="#F8A0EE" /><stop offset="0.5" stopColor="#EE4FDC" /><stop offset="0.8" stopColor="#B81EAA" /><stop offset="1" stopColor="#8A0E7E" /></radialGradient><filter height="400%" id={p + '1'} width="180%" x="-40%" y="-150%"><feGaussianBlur stdDeviation="3" /></filter><filter height="260%" id={p + '2'} width="180%" x="-40%" y="-80%"><feGaussianBlur stdDeviation="1" /></filter><filter height="200%" id={p + '3'} width="200%" x="-50%" y="-50%"><feGaussianBlur stdDeviation="5" /></filter><filter height="140%" id={p + '4'} width="140%" x="-20%" y="-20%"><feGaussianBlur stdDeviation="0.35" /></filter><linearGradient id={p + '5'} x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#FFFFFF" stopOpacity="0.55" /></linearGradient><linearGradient id={p + '6'} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#565068" /><stop offset="0.45" stopColor="#211D2B" /><stop offset="1" stopColor="#0B0910" /></linearGradient></defs>
      <ellipse cx="60" cy="120" fill="#E23BD0" filter={`url(#${p}1)`} opacity={0.45} rx="44" ry="6.5" />
      <ellipse cx="60" cy="118.5" fill="#3D003A" filter={`url(#${p}2)`} opacity={0.32} rx="28" ry="3" />
      <ellipse cx="70" cy="119.5" fill="#FFD0FA" filter={`url(#${p}2)`} opacity={0.8} rx="13" ry="1.8" />
      <circle cx="14" cy="76" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="106" cy="76" fill={`url(#${p}0)`} r="9.5" />
      <path d="M47,46 C49,33 55,27 60,27 C65,27 71,33 73,46 Z" fill={`url(#${p}0)`} />
      <ellipse cx="60" cy="76" fill={`url(#${p}0)`} rx="46" ry="36" />
      <ellipse cx="60" cy="76" fill="none" filter={`url(#${p}2)`} opacity={0.6} rx="46" ry="36" stroke="#FFD0FA" strokeWidth="3" />
      <ellipse cx="62" cy="97" fill="#FFEDFD" filter={`url(#${p}3)`} opacity={0.5} rx="30" ry="11" />
      <path d="M103,86 C97,100 83,108.5 67,110.5" fill="none" filter={`url(#${p}4)`} opacity={0.8} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="2" />
      <path d="M22,66 C25,58 33,53.5 41,54 C35,58 31,64 29.5,72 C25,72 22,70 22,66 Z" fill={`url(#${p}5)`} filter={`url(#${p}4)`} />
      <circle cx="46.5" cy="52.5" fill="#FFFFFF" opacity={0.9} r="1.7" />
      <ellipse cx="11" cy="73" fill="#FFFFFF" opacity={0.8} rx="1.6" ry="2.4" />
      <g className="mascot-face">
        <path d="M39,75 Q46,67.5 53,75" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
        <path d="M67,75 Q74,67.5 81,75" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
      </g>
      <ellipse cx="57" cy="45.5" fill="#3D003A" filter={`url(#${p}2)`} opacity={0.42} rx="30" ry="5" />
      <ellipse cx="55" cy="36" fill={`url(#${p}6)`} rx="32" ry="12" transform="rotate(-9 55 36)" />
      <path d="M27,35 C34,29 46,26 58,26.5" fill="none" filter={`url(#${p}4)`} opacity={0.55} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.4" />
      <ellipse cx="40" cy="32" fill="#FFFFFF" filter={`url(#${p}2)`} opacity={0.35} rx="9" ry="2.2" transform="rotate(-12 40 32)" />
      <path d="M61,25 L64.5,17.5" fill="none" stroke="#2D2839" strokeLinecap="round" strokeWidth="3" />
      <circle cx="64.8" cy="17" fill="#3A3548" r="1.9" />
    </>
  ),
  ganza: p => (
    <>
      <defs><radialGradient cx="44" cy="38" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFFBE0" /><stop offset="0.2" stopColor="#FFE566" /><stop offset="0.5" stopColor="#FFC400" /><stop offset="0.8" stopColor="#F09400" /><stop offset="1" stopColor="#D67A00" /></radialGradient><radialGradient cx="60" cy="64" gradientTransform="translate(60 64) scale(0.84 1) translate(-60 -64)" gradientUnits="userSpaceOnUse" id={p + '1'} r="49"><stop offset="0" stopColor="#FFF3A8" stopOpacity="0" /><stop offset="0.76" stopColor="#FFF3A8" stopOpacity="0" /><stop offset="0.92" stopColor="#FFF3A8" stopOpacity="0.7" /><stop offset="1" stopColor="#FFF3A8" stopOpacity="0.25" /></radialGradient><filter height="400%" id={p + '2'} width="180%" x="-40%" y="-150%"><feGaussianBlur stdDeviation="3" /></filter><filter height="260%" id={p + '3'} width="180%" x="-40%" y="-80%"><feGaussianBlur stdDeviation="1" /></filter><filter height="200%" id={p + '4'} width="200%" x="-50%" y="-50%"><feGaussianBlur stdDeviation="5" /></filter><filter height="140%" id={p + '5'} width="140%" x="-20%" y="-20%"><feGaussianBlur stdDeviation="0.35" /></filter><linearGradient id={p + '6'} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#565068" /><stop offset="0.45" stopColor="#211D2B" /><stop offset="1" stopColor="#0B0910" /></linearGradient><linearGradient id={p + '7'} x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#FFFFFF" stopOpacity="0.55" /></linearGradient></defs>
      <ellipse cx="60" cy="120" fill="#FFB400" filter={`url(#${p}2)`} opacity={0.45} rx="40" ry="6.5" />
      <ellipse cx="60" cy="118.5" fill="#6A3A00" filter={`url(#${p}3)`} opacity={0.32} rx="24" ry="3" />
      <ellipse cx="68" cy="119.5" fill="#FFF3A8" filter={`url(#${p}3)`} opacity={0.8} rx="12" ry="1.8" />
      <circle cx="21" cy="72" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="99" cy="72" fill={`url(#${p}0)`} r="9.5" />
      <path d="M47,24 C49,12 54,6 60,6 C66,6 71,12 73,24 Z" fill={`url(#${p}0)`} />
      <path d="M60,16 C84,16 100,40 100,70 C100,96 84,112 60,112 C36,112 20,96 20,70 C20,40 36,16 60,16 Z" fill={`url(#${p}0)`} />
      <path d="M60,16 C84,16 100,40 100,70 C100,96 84,112 60,112 C36,112 20,96 20,70 C20,40 36,16 60,16 Z" fill={`url(#${p}1)`} />
      <ellipse cx="62" cy="95" fill="#FFF8D0" filter={`url(#${p}4)`} opacity={0.55} rx="27" ry="13" />
      <path d="M97,82 C93,97 83,107 68,110.5" fill="none" filter={`url(#${p}5)`} opacity={0.8} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="2" />
      <path d="M22.5,62 C23,52 26,43 31,36" fill="none" filter={`url(#${p}5)`} opacity={0.5} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.2" />
      <path d="M32,33 C36,24 46,19.5 55,21 C49,25.5 43.5,33 41,43 C36,42 32,38.5 32,33 Z" fill={`url(#${p}7)`} filter={`url(#${p}5)`} />
      <circle cx="60.5" cy="20.5" fill="#FFFFFF" opacity={0.9} r="1.8" />
      <ellipse cx="57" cy="9.5" fill="#FFFFFF" opacity={0.85} rx="2.4" ry="1.4" transform="rotate(-30 57 9.5)" />
      <ellipse cx="17.5" cy="68.5" fill="#FFFFFF" opacity={0.85} rx="1.8" ry="2.8" />
      <ellipse cx="96" cy="68.5" fill="#FFFFFF" opacity={0.6} rx="1.4" ry="2.4" />
      <g filter={`url(#${p}3)`} opacity={0.3}>
        <circle cx="48.4" cy="68.6" fill="none" r="9.5" stroke="#6A3A00" strokeWidth="3.2" />
        <circle cx="74.4" cy="68.6" fill="none" r="9.5" stroke="#6A3A00" strokeWidth="3.2" />
      </g>
      <circle cx="47" cy="66" fill="#FFFFFF61" r="9.5" stroke={`url(#${p}6)`} strokeWidth="3.3" />
      <circle cx="73" cy="66" fill="#FFFFFF61" r="9.5" stroke={`url(#${p}6)`} strokeWidth="3.3" />
      <path d="M56.4,64.6 Q60,61.4 63.6,64.6" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
      <path d="M39.6,61.5 A8.6,8.6 0 0 1 46.5,57.2" fill="none" opacity={0.95} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.3" />
      <path d="M65.6,61.5 A8.6,8.6 0 0 1 72.5,57.2" fill="none" opacity={0.95} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.3" />
      <path d="M49.5,60.5 L52.5,63.5 M51.4,59.6 L53.4,61.6" fill="none" opacity={0.7} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="0.9" />
      <path d="M75.5,60.5 L78.5,63.5 M77.4,59.6 L79.4,61.6" fill="none" opacity={0.7} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="0.9" />
      <g className="mascot-eyes">
        <circle cx="47" cy="67" fill="#17141F" r="3.1" />
        <circle cx="73" cy="67" fill="#17141F" r="3.1" />
        <circle cx="48.1" cy="65.8" fill="#FFFFFF" r="1.05" />
        <circle cx="74.1" cy="65.8" fill="#FFFFFF" r="1.05" />
      </g>
      <ellipse cx="61" cy="108.6" fill="#6A3A00" filter={`url(#${p}3)`} opacity={0.3} rx="14" ry="2.4" />
      <path d="M60,103 L46,95.6 Q44.6,103 46,110.4 Z" fill={`url(#${p}6)`} />
      <path d="M60,103 L74,95.6 Q75.4,103 74,110.4 Z" fill={`url(#${p}6)`} />
      <path d="M47.4,97.4 L55,101.2" fill="none" opacity={0.55} stroke="#FFFFFF" strokeLinecap="round" />
      <path d="M72.6,97.4 L65,101.2" fill="none" opacity={0.35} stroke="#FFFFFF" strokeLinecap="round" />
      <path d="M50,103 L56,103 M64,103 L70,103" fill="none" opacity={0.5} stroke="#000000" strokeLinecap="round" strokeWidth="0.9" />
      <rect fill="#2D2839" height="7.6" rx="2.6" width="7.2" x="56.4" y="99.2" />
      <path d="M57.6,100.6 L61,100.6" fill="none" opacity={0.7} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="0.9" />
    </>
  ),
  mutoni: p => (
    <>
      <defs><radialGradient cx="42" cy="44" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFF6F9" /><stop offset="0.2" stopColor="#FFC9D8" /><stop offset="0.5" stopColor="#FF8FB0" /><stop offset="0.8" stopColor="#E5527E" /><stop offset="1" stopColor="#BE3562" /></radialGradient><filter height="400%" id={p + '1'} width="180%" x="-40%" y="-150%"><feGaussianBlur stdDeviation="3" /></filter><filter height="260%" id={p + '2'} width="180%" x="-40%" y="-80%"><feGaussianBlur stdDeviation="1" /></filter><filter height="200%" id={p + '3'} width="200%" x="-50%" y="-50%"><feGaussianBlur stdDeviation="5" /></filter><filter height="140%" id={p + '4'} width="140%" x="-20%" y="-20%"><feGaussianBlur stdDeviation="0.35" /></filter><linearGradient id={p + '5'} x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#FFFFFF" stopOpacity="0.55" /></linearGradient><linearGradient id={p + '6'} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#565068" /><stop offset="0.45" stopColor="#211D2B" /><stop offset="1" stopColor="#0B0910" /></linearGradient></defs>
      <ellipse cx="60" cy="120" fill="#FF7CA4" filter={`url(#${p}1)`} opacity={0.45} rx="42" ry="6.5" />
      <ellipse cx="60" cy="118.5" fill="#5A0A28" filter={`url(#${p}2)`} opacity={0.32} rx="26" ry="3" />
      <ellipse cx="69" cy="119.5" fill="#FFDCE6" filter={`url(#${p}2)`} opacity={0.8} rx="12" ry="1.8" />
      <circle cx="47" cy="31" fill={`url(#${p}0)`} r="12" />
      <circle cx="73" cy="31" fill={`url(#${p}0)`} r="12" />
      <circle cx="60" cy="70" fill={`url(#${p}0)`} r="42" />
      <circle cx="60" cy="70" fill="none" filter={`url(#${p}2)`} opacity={0.6} r="42" stroke="#FFDCE6" strokeWidth="3" />
      <ellipse cx="62" cy="96" fill="#FFF6F9" filter={`url(#${p}3)`} opacity={0.5} rx="27" ry="12" />
      <path d="M99,85 C94,98 83,108 68,111" fill="none" filter={`url(#${p}4)`} opacity={0.8} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="2" />
      <path d="M31,51 C34,42 42,36.5 50,37 C44.5,41.5 40.5,48 39,56 C34.5,56 31,54.5 31,51 Z" fill={`url(#${p}5)`} filter={`url(#${p}4)`} />
      <circle cx="55.5" cy="35.5" fill="#FFFFFF" opacity={0.9} r="1.7" />
      <ellipse cx="37" cy="80" fill="#FF4C82" filter={`url(#${p}2)`} opacity={0.4} rx="5.5" ry="3.2" />
      <ellipse cx="83" cy="80" fill="#FF4C82" filter={`url(#${p}2)`} opacity={0.4} rx="5.5" ry="3.2" />
      <g className="mascot-face">
        <path d="M39,68 Q46,74.5 53,68" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
        <path d="M67,68 Q74,74.5 81,68" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
        <path d="M39,68 L36.4,66.2 M81,68 L83.6,66.2" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="2.2" />
      </g>
      <path d="M18.4,64.5 C18.4,17 104.4,17 104.4,64.5" fill="none" filter={`url(#${p}2)`} opacity={0.28} stroke="#5A0A28" strokeLinecap="round" strokeWidth="4.6" />
      <path d="M17,62 C17,14 103,14 103,62" fill="none" stroke="#211D2B" strokeLinecap="round" strokeWidth="4.8" />
      <path d="M31,34 C39,27.5 48,24.5 58,24" fill="none" filter={`url(#${p}4)`} opacity={0.5} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.1" />
      <rect fill="#5A0A28" filter={`url(#${p}2)`} height="32" opacity={0.3} rx="9.5" width="19" x="8.4" y="57" />
      <rect fill="#5A0A28" filter={`url(#${p}2)`} height="32" opacity={0.3} rx="9.5" width="19" x="95.4" y="57" />
      <rect fill={`url(#${p}6)`} height="32" rx="9.5" width="19" x="7" y="54" />
      <rect fill={`url(#${p}6)`} height="32" rx="9.5" width="19" x="94" y="54" />
      <path d="M10.8,63 C10.8,59.6 12.6,57.6 15.4,57.2" fill="none" opacity={0.6} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.2" />
      <path d="M97.8,63 C97.8,59.6 99.6,57.6 102.4,57.2" fill="none" opacity={0.6} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.2" />
    </>
  ),
  kagabo: p => (
    <>
      <defs><radialGradient cx="42" cy="50" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#EAFFFB" /><stop offset="0.2" stopColor="#8CF0E4" /><stop offset="0.5" stopColor="#22CFC0" /><stop offset="0.8" stopColor="#0E9C92" /><stop offset="1" stopColor="#087A72" /></radialGradient><filter height="400%" id={p + '1'} width="180%" x="-40%" y="-150%"><feGaussianBlur stdDeviation="3" /></filter><filter height="260%" id={p + '2'} width="180%" x="-40%" y="-80%"><feGaussianBlur stdDeviation="1" /></filter><filter height="200%" id={p + '3'} width="200%" x="-50%" y="-50%"><feGaussianBlur stdDeviation="5" /></filter><filter height="140%" id={p + '4'} width="140%" x="-20%" y="-20%"><feGaussianBlur stdDeviation="0.35" /></filter><linearGradient id={p + '5'} x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#FFFFFF" stopOpacity="0.55" /></linearGradient><linearGradient id={p + '6'} x1="0" x2="1" y1="0" y2="0"><stop offset="0" stopColor="#4A455C" /><stop offset="0.5" stopColor="#211D2B" /><stop offset="1" stopColor="#0B0910" /></linearGradient></defs>
      <ellipse cx="60" cy="120.5" fill="#18C4B6" filter={`url(#${p}1)`} opacity={0.45} rx="44" ry="6" />
      <ellipse cx="60" cy="119" fill="#003A36" filter={`url(#${p}2)`} opacity={0.32} rx="28" ry="3" />
      <ellipse cx="70" cy="120" fill="#C8FFF6" filter={`url(#${p}2)`} opacity={0.8} rx="13" ry="1.8" />
      <circle cx="19" cy="84" fill={`url(#${p}0)`} r="9" />
      <circle cx="101" cy="84" fill={`url(#${p}0)`} r="9" />
      <path d="M60,28 C73,28 81,39 85,54 C94,62 102,75 102,89 C102,105 86,113 60,113 C34,113 18,105 18,89 C18,75 26,62 35,54 C39,39 47,28 60,28 Z" fill={`url(#${p}0)`} />
      <path d="M60,28 C73,28 81,39 85,54 C94,62 102,75 102,89 C102,105 86,113 60,113 C34,113 18,105 18,89 C18,75 26,62 35,54 C39,39 47,28 60,28 Z" fill="none" filter={`url(#${p}2)`} opacity={0.55} stroke="#C8FFF6" strokeWidth="3" />
      <ellipse cx="62" cy="98" fill="#EAFFFB" filter={`url(#${p}3)`} opacity={0.5} rx="28" ry="11" />
      <path d="M99.5,95 C96,104 84,110 70,111.5" fill="none" filter={`url(#${p}4)`} opacity={0.8} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="2" />
      <path d="M21,87 C21.5,79 25,71 30,65" fill="none" filter={`url(#${p}4)`} opacity={0.5} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.2" />
      <path d="M40,54 C41,46.5 45.5,41.5 51,39.5 C48.5,44 47.2,49.5 47,56 C43.5,57 40.5,56.5 40,54 Z" fill={`url(#${p}5)`} filter={`url(#${p}4)`} />
      <circle cx="36" cy="62.5" fill="#FFFFFF" opacity={0.9} r="1.6" />
      <ellipse cx="16" cy="81" fill="#FFFFFF" opacity={0.8} rx="1.6" ry="2.4" />
      <g className="mascot-eyes">
        <circle cx="48" cy="76" fill="#17141F" r="4.1" />
        <circle cx="72" cy="76" fill="#17141F" r="4.1" />
        <circle cx="49.5" cy="74.4" fill="#FFFFFF" r="1.4" />
        <circle cx="73.5" cy="74.4" fill="#FFFFFF" r="1.4" />
        <circle cx="46.8" cy="77.6" fill="#FFFFFF" opacity={0.6} r="0.7" />
        <circle cx="70.8" cy="77.6" fill="#FFFFFF" opacity={0.6} r="0.7" />
      </g>
      <ellipse cx="62" cy="39.5" fill="#003A36" filter={`url(#${p}2)`} opacity={0.38} rx="14" ry="3" />
      <g transform="rotate(12 60 35)">
        <path d="M46.5,34.5 Q60,40.5 73.5,34.5 L61.2,9 Q60,7.4 58.8,9 Z" fill={`url(#${p}6)`} />
        <path d="M55.5,16 L50.8,31.5" fill="none" opacity={0.5} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="1.3" />
        <path d="M50,30.5 Q60,35 70,30.5" fill="none" opacity={0.3} stroke="#FFFFFF" strokeLinecap="round" />
        <circle cx="60" cy="8" fill="#3A3548" r="3.6" />
        <circle cx="58.9" cy="6.9" fill="#FFFFFF" opacity={0.75} r="1" />
      </g>
    </>
  ),
  helper: p => (
    <>
      <defs><radialGradient cx="44" cy="38" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFFFFF" /><stop offset="0.2" stopColor="#F6F4FA" /><stop offset="0.5" stopColor="#E4E1EC" /><stop offset="0.8" stopColor="#C2BED0" /><stop offset="1" stopColor="#A49FB8" /></radialGradient><filter height="400%" id={p + '1'} width="180%" x="-40%" y="-150%"><feGaussianBlur stdDeviation="3" /></filter><filter height="260%" id={p + '2'} width="180%" x="-40%" y="-80%"><feGaussianBlur stdDeviation="1" /></filter><filter height="200%" id={p + '3'} width="200%" x="-50%" y="-50%"><feGaussianBlur stdDeviation="5" /></filter><filter height="140%" id={p + '4'} width="140%" x="-20%" y="-20%"><feGaussianBlur stdDeviation="0.35" /></filter><linearGradient id={p + '5'} x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#FFFFFF" stopOpacity="0.6" /></linearGradient></defs>
      <ellipse cx="60" cy="120" fill="#B9B5C8" filter={`url(#${p}1)`} opacity={0.55} rx="28" ry="5" />
      <ellipse cx="60" cy="118.6" fill="#3A3550" filter={`url(#${p}2)`} opacity={0.28} rx="17" ry="2.4" />
      <ellipse cx="65" cy="119.4" fill="#FFFFFF" filter={`url(#${p}2)`} opacity={0.85} rx="8" ry="1.4" />
      <g transform="translate(60 113) scale(0.66) translate(-60 -112)">
        <circle cx="21" cy="72" fill={`url(#${p}0)`} r="9.5" />
        <circle cx="99" cy="72" fill={`url(#${p}0)`} r="9.5" />
        <path d="M47,24 C49,12 54,6 60,6 C66,6 71,12 73,24 Z" fill={`url(#${p}0)`} />
        <path d="M60,16 C84,16 100,40 100,70 C100,96 84,112 60,112 C36,112 20,96 20,70 C20,40 36,16 60,16 Z" fill={`url(#${p}0)`} />
        <path d="M60,16 C84,16 100,40 100,70 C100,96 84,112 60,112 C36,112 20,96 20,70 C20,40 36,16 60,16 Z" fill="none" filter={`url(#${p}2)`} opacity={0.75} stroke="#FFFFFF" strokeWidth="3.5" />
        <ellipse cx="62" cy="95" fill="#FFFFFF" filter={`url(#${p}3)`} opacity={0.6} rx="27" ry="13" />
        <path d="M97,82 C93,97 83,107 68,110.5" fill="none" filter={`url(#${p}4)`} opacity={0.9} stroke="#FFFFFF" strokeLinecap="round" strokeWidth="2.4" />
        <path d="M32,33 C36,24 46,19.5 55,21 C49,25.5 43.5,33 41,43 C36,42 32,38.5 32,33 Z" fill={`url(#${p}5)`} filter={`url(#${p}4)`} />
        <circle cx="60.5" cy="20.5" fill="#FFFFFF" opacity={0.95} r="2" />
        <ellipse cx="17.5" cy="68.5" fill="#FFFFFF" opacity={0.9} rx="1.8" ry="2.8" />
        <g className="mascot-eyes">
          <circle cx="47" cy="68" fill="#17141F" r="4.6" />
          <circle cx="73" cy="68" fill="#17141F" r="4.6" />
          <circle cx="48.7" cy="66.2" fill="#FFFFFF" r="1.6" />
          <circle cx="74.7" cy="66.2" fill="#FFFFFF" r="1.6" />
        </g>
      </g>
    </>
  ),
}

export const SMALL: Record<MascotName, Art> = {
  stella: p => (
    <>
      <defs><radialGradient cx="46" cy="44" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFF1EA" /><stop offset="0.2" stopColor="#FFB094" /><stop offset="0.5" stopColor="#FF6A3D" /><stop offset="0.8" stopColor="#D83A12" /><stop offset="1" stopColor="#A82A06" /></radialGradient></defs>
      <circle cx="21" cy="80" fill={`url(#${p}0)`} r="9" />
      <circle cx="99" cy="80" fill={`url(#${p}0)`} r="9" />
      <path d="M60,10 C68,10 74,17 80,30 L104,84 C112,102 100,114 82,114 L38,114 C20,114 8,102 16,84 L40,30 C46,17 52,10 60,10 Z" fill={`url(#${p}0)`} />
      <path d="M45,35 C47,27 52,20 58,18 C55,23.5 52.5,30.5 51.5,39 C48,39.5 45.5,38 45,35 Z" fill="#FFFFFF" opacity={0.85} />
      <g className="mascot-face">
        <rect fill="#17141F" height="16" rx="8" width="25" x="33" y="64" />
        <rect fill="#17141F" height="16" rx="8" width="25" x="62" y="64" />
        <path d="M57,70 Q60,67.4 63,70" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
      </g>
    </>
  ),
  frank: p => (
    <>
      <defs><radialGradient cx="44" cy="34" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#EAF4FF" /><stop offset="0.2" stopColor="#8CC0FF" /><stop offset="0.5" stopColor="#3D8BFF" /><stop offset="0.8" stopColor="#1A55E0" /><stop offset="1" stopColor="#0F3CB4" /></radialGradient></defs>
      <circle cx="27" cy="64" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="93" cy="64" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="52" cy="12" fill={`url(#${p}0)`} r="7.5" />
      <circle cx="66" cy="9" fill={`url(#${p}0)`} r="6.5" />
      <rect fill={`url(#${p}0)`} height="98" rx="33" width="66" x="27" y="14" />
      <path d="M36,30 C39,23 46,19.5 52,21 C47.5,25 44,31 42.5,39 C38.5,38 36,35 36,30 Z" fill="#FFFFFF" opacity={0.85} />
      <g className="mascot-eyes">
        <circle cx="48" cy="56" fill="#FFFFFF" r="9.5" />
        <circle cx="72" cy="56" fill="#FFFFFF" r="9.5" />
        <circle cx="49.5" cy="54.5" fill="#17141F" r="4.6" />
        <circle cx="73.5" cy="54.5" fill="#17141F" r="4.6" />
      </g>
    </>
  ),
  shema: p => (
    <>
      <defs><radialGradient cx="40" cy="42" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#F6FFE0" /><stop offset="0.2" stopColor="#CFF57A" /><stop offset="0.5" stopColor="#9BE532" /><stop offset="0.8" stopColor="#5FB010" /><stop offset="1" stopColor="#3F8A00" /></radialGradient></defs>
      <circle cx="17" cy="68" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="103" cy="68" fill={`url(#${p}0)`} r="9.5" />
      <path d="M47,32 C49,19 55,13 60,13 C65,13 71,19 73,32 Z" fill={`url(#${p}0)`} />
      <rect fill={`url(#${p}0)`} height="88" rx="32" width="86" x="17" y="24" />
      <path d="M27,40 C30,33 38,29.5 46,31 C40,35 36,41 34.5,49 C30,48 27,45 27,40 Z" fill="#FFFFFF" opacity={0.85} />
      <g className="mascot-eyes">
        <circle cx="46" cy="62" fill="#17141F" r="3.6" />
      </g>
      <circle cx="74" cy="61" fill="#FFFFFF66" r="10.5" stroke="#17141F" strokeWidth="3.6" />
      <g className="mascot-eyes">
        <circle cx="74" cy="62" fill="#17141F" r="3.4" />
      </g>
      <path d="M84,65 C90,76 90,92 86,104" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="1.8" />
      <path d="M60,84 C55,79 46,81 43,88 C49,86 55,90 60,84 C65,90 71,86 77,88 C74,81 65,79 60,84 Z" fill="#17141F" />
    </>
  ),
  teta: p => (
    <>
      <defs><radialGradient cx="38" cy="58" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFEDFD" /><stop offset="0.2" stopColor="#F8A0EE" /><stop offset="0.5" stopColor="#EE4FDC" /><stop offset="0.8" stopColor="#B81EAA" /><stop offset="1" stopColor="#8A0E7E" /></radialGradient></defs>
      <circle cx="14" cy="76" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="106" cy="76" fill={`url(#${p}0)`} r="9.5" />
      <ellipse cx="60" cy="76" fill={`url(#${p}0)`} rx="46" ry="36" />
      <path d="M22,66 C25,58 33,53.5 41,54 C35,58 31,64 29.5,72 C25,72 22,70 22,66 Z" fill="#FFFFFF" opacity={0.85} />
      <g className="mascot-face">
        <path d="M39,75 Q46,67.5 53,75" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3.4" />
        <path d="M67,75 Q74,67.5 81,75" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3.4" />
      </g>
      <ellipse cx="55" cy="36" fill="#17141F" rx="32" ry="12" transform="rotate(-9 55 36)" />
      <path d="M61,25 L64.5,17.5" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
    </>
  ),
  ganza: p => (
    <>
      <defs><radialGradient cx="44" cy="38" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFFBE0" /><stop offset="0.2" stopColor="#FFE566" /><stop offset="0.5" stopColor="#FFC400" /><stop offset="0.8" stopColor="#F09400" /><stop offset="1" stopColor="#D67A00" /></radialGradient></defs>
      <circle cx="21" cy="72" fill={`url(#${p}0)`} r="9.5" />
      <circle cx="99" cy="72" fill={`url(#${p}0)`} r="9.5" />
      <path d="M47,24 C49,12 54,6 60,6 C66,6 71,12 73,24 Z" fill={`url(#${p}0)`} />
      <path d="M60,16 C84,16 100,40 100,70 C100,96 84,112 60,112 C36,112 20,96 20,70 C20,40 36,16 60,16 Z" fill={`url(#${p}0)`} />
      <path d="M32,33 C36,24 46,19.5 55,21 C49,25.5 43.5,33 41,43 C36,42 32,38.5 32,33 Z" fill="#FFFFFF" opacity={0.85} />
      <circle cx="47" cy="66" fill="#FFFFFF66" r="9.5" stroke="#17141F" strokeWidth="3.6" />
      <circle cx="73" cy="66" fill="#FFFFFF66" r="9.5" stroke="#17141F" strokeWidth="3.6" />
      <path d="M56.4,64.6 Q60,61.4 63.6,64.6" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3" />
      <g className="mascot-eyes">
        <circle cx="47" cy="67" fill="#17141F" r="3.4" />
        <circle cx="73" cy="67" fill="#17141F" r="3.4" />
      </g>
      <path d="M60,103 L46,95.6 Q44.6,103 46,110.4 Z M60,103 L74,95.6 Q75.4,103 74,110.4 Z" fill="#17141F" />
    </>
  ),
  mutoni: p => (
    <>
      <defs><radialGradient cx="42" cy="44" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFF6F9" /><stop offset="0.2" stopColor="#FFC9D8" /><stop offset="0.5" stopColor="#FF8FB0" /><stop offset="0.8" stopColor="#E5527E" /><stop offset="1" stopColor="#BE3562" /></radialGradient></defs>
      <circle cx="47" cy="31" fill={`url(#${p}0)`} r="12" />
      <circle cx="73" cy="31" fill={`url(#${p}0)`} r="12" />
      <circle cx="60" cy="70" fill={`url(#${p}0)`} r="42" />
      <path d="M31,51 C34,42 42,36.5 50,37 C44.5,41.5 40.5,48 39,56 C34.5,56 31,54.5 31,51 Z" fill="#FFFFFF" opacity={0.85} />
      <g className="mascot-face">
        <path d="M39,68 Q46,74.5 53,68" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3.4" />
        <path d="M67,68 Q74,74.5 81,68" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="3.4" />
      </g>
      <path d="M17,62 C17,14 103,14 103,62" fill="none" stroke="#17141F" strokeLinecap="round" strokeWidth="5" />
      <rect fill="#17141F" height="32" rx="9.5" width="19" x="7" y="54" />
      <rect fill="#17141F" height="32" rx="9.5" width="19" x="94" y="54" />
    </>
  ),
  kagabo: p => (
    <>
      <defs><radialGradient cx="42" cy="50" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#EAFFFB" /><stop offset="0.2" stopColor="#8CF0E4" /><stop offset="0.5" stopColor="#22CFC0" /><stop offset="0.8" stopColor="#0E9C92" /><stop offset="1" stopColor="#087A72" /></radialGradient></defs>
      <circle cx="19" cy="84" fill={`url(#${p}0)`} r="9" />
      <circle cx="101" cy="84" fill={`url(#${p}0)`} r="9" />
      <path d="M60,28 C73,28 81,39 85,54 C94,62 102,75 102,89 C102,105 86,113 60,113 C34,113 18,105 18,89 C18,75 26,62 35,54 C39,39 47,28 60,28 Z" fill={`url(#${p}0)`} />
      <path d="M40,54 C41,46.5 45.5,41.5 51,39.5 C48.5,44 47.2,49.5 47,56 C43.5,57 40.5,56.5 40,54 Z" fill="#FFFFFF" opacity={0.85} />
      <g className="mascot-eyes">
        <circle cx="48" cy="76" fill="#17141F" r="4.4" />
        <circle cx="72" cy="76" fill="#17141F" r="4.4" />
      </g>
      <g transform="rotate(12 60 35)">
        <path d="M46.5,34.5 Q60,40.5 73.5,34.5 L61.2,9 Q60,7.4 58.8,9 Z" fill="#17141F" />
        <circle cx="60" cy="8" fill="#3A3548" r="3.8" />
      </g>
    </>
  ),
  helper: p => (
    <>
      <defs><radialGradient cx="44" cy="38" gradientUnits="userSpaceOnUse" id={p + '0'} r="94"><stop offset="0" stopColor="#FFFFFF" /><stop offset="0.2" stopColor="#F6F4FA" /><stop offset="0.5" stopColor="#E4E1EC" /><stop offset="0.8" stopColor="#C2BED0" /><stop offset="1" stopColor="#A49FB8" /></radialGradient></defs>
      <g transform="translate(60 113) scale(0.66) translate(-60 -112)">
        <circle cx="21" cy="72" fill={`url(#${p}0)`} r="9.5" />
        <circle cx="99" cy="72" fill={`url(#${p}0)`} r="9.5" />
        <path d="M47,24 C49,12 54,6 60,6 C66,6 71,12 73,24 Z" fill={`url(#${p}0)`} />
        <path d="M60,16 C84,16 100,40 100,70 C100,96 84,112 60,112 C36,112 20,96 20,70 C20,40 36,16 60,16 Z" fill={`url(#${p}0)`} />
        <path d="M32,33 C36,24 46,19.5 55,21 C49,25.5 43.5,33 41,43 C36,42 32,38.5 32,33 Z" fill="#FFFFFF" opacity={0.85} />
        <g className="mascot-eyes">
          <circle cx="47" cy="68" fill="#17141F" r="4.6" />
          <circle cx="73" cy="68" fill="#17141F" r="4.6" />
        </g>
      </g>
    </>
  ),
}

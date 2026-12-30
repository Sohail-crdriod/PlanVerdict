import { Cloud, Database, Server, ShieldCheck } from "lucide-react";

const satellites = [
  { Icon: Cloud, x: 102, y: 109, path: "M102 130v46l100 53" },
  { Icon: Database, x: 510, y: 100, path: "M510 124v52l-100 53" },
  { Icon: Server, x: 66, y: 289, path: "M66 289l75 -41 76 41" },
  { Icon: ShieldCheck, x: 542, y: 293, path: "M542 293l-83 -45 -76 41" },
];

export function PlanArt() {
  return (
    <svg viewBox="0 0 600 440" className="plan-art" aria-hidden="true" fill="none">
      <defs>
        <pattern id="mesh" width="86" height="46" patternUnits="userSpaceOnUse">
          <path d="M0 23 43 0 86 23 43 46Z" stroke="#9881ff" strokeOpacity=".24" strokeWidth=".75"/>
          <circle cx="43" r="2" fill="#ad98ff"/>
        </pattern>
        <radialGradient id="fade"><stop offset=".43" stopColor="white"/><stop offset="1" stopColor="white" stopOpacity="0"/></radialGradient>
        <mask id="edges"><ellipse cx="300" cy="224" rx="392" ry="231" fill="url(#fade)"/></mask>
        <linearGradient id="face" x2=".7" y2="1">
          <stop stopColor="#8570ff"/><stop offset=".46" stopColor="#5634ce"/><stop offset="1" stopColor="#9266ff"/>
        </linearGradient>
        <linearGradient id="wall">
          {["#8460ff","#321c86","#6133e5","#b69aff","#6234ff","#372398","#906bff"].map((color,i)=>
            <stop key={i} offset={[0,.08,.47,.5,.53,.91,1][i]} stopColor={color}/>)}
        </linearGradient>
        <linearGradient id="glass" x2=".25" y2="1"><stop stopColor="#39315c"/><stop offset="1" stopColor="#121024"/></linearGradient>
        <path id="slab" d="M-139 -8 -17 -75 Q0 -84 17 -75 L139 -8 Q154 0 139 8 L17 75 Q0 84 -17 75 L-139 8 Q-154 0 -139 -8Z"/>
        <filter id="bloom" x="-60%" y="-80%" width="220%" height="260%"><feGaussianBlur stdDeviation="9"/></filter>
      </defs>
      <g mask="url(#edges)"><path fill="url(#mesh)" d="M-80 0h760v440H-80z"/></g>
      {satellites.map(({path})=><g key={path}>
        <path d={path} stroke="#8162fe" strokeWidth="2"/>
        <path d={path} stroke="#eeeaff" strokeWidth="2.5" strokeDasharray="9 171" className="signal"/>
      </g>)}
      <g className="hover-stack">
        {[289,236,183,130].map((y,i)=><g key={y} transform={`translate(300 ${y})`}>
          <use href="#slab" y="22" fill="#8042ff" filter="url(#bloom)"/>
          <path d="M-146.5 0v19q0 4 7.5 8l122 67q17 9 34 0l122 -67q7.5 -4 7.5 -8V0" fill={i===3?"url(#wall)":"#191338"} stroke="#aa8aff" strokeWidth="1.4"/>
          <use href="#slab" fill={i===3?"url(#face)":"url(#glass)"} stroke="#cfbdff" strokeWidth="1.8"/>
          <use href="#slab" transform="scale(.91)" stroke="#d6cdff" opacity=".38"/>
          {i<3 && <use href="#slab" y="-8" stroke="#a468ff" strokeWidth="14" filter="url(#bloom)"/>}
          {[0,1,2].map(j=><circle key={j} cx={-124+j*8} cy={23+j*4.4} r="2" fill="#ded6ff"/>)}
        </g>)}
        <g transform="matrix(1.32 .18 -.35 .92 259 83)" fill="#f7f5ff">
          <path d="M0 0l27 10v29L0 29zm31 12 27 10v29L31 41zm0 34 27 10v29L31 75z"/>
          <path d="M62 22 89 12v29L62 51z" fill="#d7caff"/>
        </g>
      </g>
      {satellites.map(({x,y,Icon})=><g key={x} transform={`translate(${x} ${y})`}>
        <rect x="-30" y="-26" width="60" height="60" rx="15" fill="#4c2da1" stroke="#7356db"/>
        <rect x="-30" y="-30" width="60" height="60" rx="15" fill="url(#glass)" stroke="#a690ff" strokeWidth="1.5"/>
        <Icon x="-16" y="-16" size={32} color="#dfd6ff" strokeWidth={1.65}/>
      </g>)}
      {[[169,72],[422,100],[483,358],[181,355],[44,201],[366,39],[572,197]].map(([x,y])=>
        <path key={x} transform={`translate(${x} ${y})`} d="M0 -6Q0 0 5 0Q0 0 0 6Q0 0 -5 0Q0 0 0 -6" stroke="#bba6ff" fill="#fff"/>)}
    </svg>
  );
}

"use strict";

// The counter and order bubbles share the same illustrations.
function dishArt(index) {
  const food = [
    `<path d="M75 39q28-5 20 15-4 9-23 9" stroke-width="9" fill="none"/>
    <path d="M75 39q28-5 20 15-4 9-23 9" stroke="#fff8e1" stroke-width="3.5" fill="none"/>
    <path d="M21 31h59l-5 32q-4 11-24 11T26 63Z" fill="#ff8b69"/>
    <path d="m31 39 3 20M44 41l1 22m23-23-2 19m-10-18-1 22" stroke="#fff4dc" stroke-width="5"/>
    <ellipse cx="50" cy="32" rx="29" ry="9" fill="#8e4d3d"/>
    <path d="M50 37q-18-5-11-8 6-3 11 2 7-6 12-2 4 3-12 8" fill="#ffeccd" stroke="none"/>
    <path d="M42 16q-5-4 0-11m15 11q4-4-1-11" stroke="#fff5d7" stroke-width="4"/>`,
    `<path d="M13 56h75q-2 18-15 18H28Q15 74 13 56Z" fill="#ffbd62"/>
    <rect x="10" y="43" width="81" height="16" rx="8" fill="#955038"/>
    <path d="M14 40h74L65 56l-10-9H14Z" fill="#ffdc58"/>
    <path d="M12 32q-10 16 5 13t17-1 16 1 17-1 16 1 6-13Z" fill="#80c465"/>
    <path d="M11 34Q12 9 50 9T90 34Z" fill="#ffb45b"/>
    <path d="m30 24 2-2m8-5 3 1m5 6 4-1m7-6 4 1m9 7 2 1" stroke="#ffecae"/>`,
    `<path d="M14 39h71v28q-30 13-71-5Z" fill="#ffd37f"/>
    <path d="M14 47q46 15 71 4v8q-27 12-71-5Z" fill="#ff8492"/>
    <path d="M14 35 73 18q15 6 12 24-8 11-16 3-6 10-16 2-9 11-17-4-13 5-22-8Z" fill="#fff8e7"/>
    <path d="M47 28q1-20 21-13 6 14-13 19Z" fill="#ff6b65"/>
    <path d="m60 11 3 6 8-4-2 7" stroke="#519e70" fill="none" stroke-width="5"/>`,
    `<path d="M50 52v20m-15 1h31" stroke-width="6"/>
    <path d="M62 31 80 7l6 4-16 27" fill="#ffd783"/>
    <circle cx="35" cy="32" r="15" fill="#a0e1c8"/><circle cx="64" cy="33" r="15" fill="#ffc98c"/>
    <circle cx="51" cy="21" r="16" fill="#ff9ab0"/><circle cx="52" cy="6" r="5" fill="#f46357"/>
    <path d="M18 36h65Q76 61 50 61T18 36Z" fill="#b3a4f2"/>
    <path d="M34 43q4 8 14 10" stroke="#ffefd4" stroke-width="4" fill="none"/>`
  ];
  return `<svg viewBox="0 0 104 88" aria-hidden="true" fill="none" stroke="#37253c" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">
    <ellipse cx="51" cy="71" rx="47" ry="12" fill="#fff8e8"/>${food[index]}</svg>`;
}

function catArt(id) {
  const [fur, trim, scarf] = [
    ["#28223b","#655879","#fa795c"], ["#ffb268","#c36b47","#7fd6c4"],
    ["#fff3da","#cea4ab","#b1a3ff"], ["#a8afcd","#64658d","#ffd074"],
    ["#916256","#613944","#ff9ab4"], ["#f9dca9","#976245","#98c3fa"]
  ][id % 6];
  return `<svg class="kitty" viewBox="0 0 164 130" preserveAspectRatio="xMidYMax meet" aria-hidden="true"
      fill="${fur}" stroke="#30243d" stroke-width="3.6" stroke-linejoin="round" stroke-linecap="round">
    <path d="M46 136Q46 85 82 85T118 136"/>
    <path d="M43 93q39 18 78 0l-10 18-16 2 7 14-18-3-4-11-29-2Z" fill="${scarf}"/>
    <path d="M22 51 24 8Q25 1 31 5L60 23Q82 17 104 23L135 5Q141 3 141 9L142 51C166 125-2 125 22 51Z"/>
    <path d="m32 17 18 13-20 10Zm101 0-18 13 20 10Z" fill="#ffaca0" stroke="none"/>
    <path d="m69 26 3 8m10-9v13m13-12-3 8" stroke="${trim}" stroke-width="5"/>
    <g fill="#ffdf83" stroke-width="2.5"><ellipse cx="56" cy="61" rx="13" ry="16"/><ellipse cx="108" cy="61" rx="13" ry="16"/></g>
    <path d="M59 58v9m46-9v9" stroke-width="12"/>
    <path d="M60 56h.1m46 0h.1" stroke="white" stroke-width="4"/>
    <path d="m78 73 4 3 4-3Z" fill="#ff917e" stroke="#ff917e" stroke-width="2"/>
    <path d="M73 80q5 6 9-2 4 8 9 2" fill="none" stroke="${id%6===0 ? "#fff1df":"#36203d"}" stroke-width="2.4"/>
    <path d="m29 69-23-4m24 12L8 82m127-13 23-4m-24 12 22 5" stroke-width="2.5"/>
    <path d="M31 130q0-18 17-18t17 18m34 0q0-18 17-18t17 18" fill="#fff5df"/>
    <path d="M43 129v-6m10 6v-6m58 6v-6m10 6v-6" stroke-width="2.3"/>
    ${id%3===1 ? '<path d="M124 19 114 7q-9 11-4 21l14-3 13 7q6-9 0-19Z" fill="#ff866c"/><circle cx="124" cy="22" r="5" fill="#ffda67"/>' : ""}
    ${id%3===2 ? '<g fill="none"><circle cx="56" cy="61" r="21"/><circle cx="108" cy="61" r="21"/><path d="M77 61q5-5 10 0"/></g>' : ""}
  </svg>`;
}

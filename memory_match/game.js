"use strict";

// Original stationery and studio illustrations. Only artwork goes into the SVGs.
const cover = `<path d="M8 22 30 30V53L8 45Z" fill="#fff9e6"/>
  <path d="m34 30 22-8v23l-22 8Z" fill="#927bef"/>
  <path d="M41 6Q42 17 52 18Q42 19 41 30Q40 19 30 18Q40 17 41 6Z" fill="#ff8866"/>`;
const pictures = [
  ["Cat", "#ffe2d2", `<path d="M10 29 9 9l15 9q8-3 16 0L55 9l-1 20Q64 56 32 56T10 29Z" fill="#272341"/>
    <g fill="#ffde83"><ellipse cx="22" cy="34" rx="6" ry="8"/><ellipse cx="42" cy="34" rx="6" ry="8"/></g>
    <path d="M23 33v4m18-4v4"/><path d="m30 43 2 2 2-2" stroke="#ff997d"/>`],
  ["Pencil", "#fff2bd", `<path d="M13 38 44 7q3-3 6 0l7 7q3 3 0 6L26 51 6 58Z" fill="#ffd259"/>
    <path d="M13 38 26 51 6 58Z" fill="#fff9ed"/><path d="m39 12 5-5q3-3 6 0l7 7q3 3 0 6l-5 5Z" fill="#ff846e"/>
    <path d="M34 17 47 30M20 44 40 24M10 50l4 4-8 4Z"/>`],
  ["Coffee", "#d7f5eb", `<path d="M45 26Q60 21 60 33T44 45" stroke-width="5"/>
    <path d="M7 22h42L45 48q-1 7-8 7H20q-8 0-9-7Z" fill="#fff9ea"/>
    <path d="m17 28 3 20m8-20v20m11-20-2 20" stroke="#ff8464" stroke-width="5"/>
    <path d="M21 16q3-2 0-6m13 6q-5-4 0-10"/>`],
  ["Planet", "#e5ddff", `<circle cx="32" cy="32" r="21" fill="#af9aff"/>
    <path d="M11 34C-25 69 88 20 53 23" stroke-width="9"/><path d="M11 34C-25 69 88 20 53 23" stroke="#ffdf74" stroke-width="4"/>
    <path d="M19 27q3-8 12-9" stroke="#fff"/>`],
  ["Plant", "#d7edff", `<path d="M32 39V22M32 31Q11 31 8 10q24-3 24 21Zm0-7Q34 3 55 6 53 27 32 24Z" fill="#60c9a6"/>
    <path d="M15 36h34l-5 21H20Z" fill="#ff886b"/><rect x="12" y="32" width="40" height="8" rx="3" fill="#ffbe9b"/>`],
  ["Star", "#ffdfed", `<path d="m32 5 8 17 19 3-14 13 4 19-17-9-17 9 4-19L5 25l19-3Z" fill="#ffda64"/>
    <path d="M26 30v4m12-4v4m-9 4q3 4 6 0"/>`],
  ["Notebook", "#dcf4cc", `<rect x="12" y="7" width="40" height="50" rx="5" fill="#ff9077"/>
    <path d="M22 8v48M8 17h8M8 31h8M8 45h8"/><rect x="28" y="16" width="18" height="11" rx="2" fill="white"/>`],
  ["Bulb", "#ffedcb", `<path d="M24 44C24 37 14 35 14 23a18 18 0 1 1 36 0c0 12-10 14-10 21Z" fill="#ffcd55"/>
    <path d="M32 44V29l-6-6m6 6 6-6"/><rect x="24" y="44" width="16" height="9" rx="2" fill="#a697ef"/><path d="M29 58h6"/>`],
];

const $ = id => document.getElementById(id);
const board = $("board");
const levels = document.querySelectorAll("[data-pairs]");
let size, first, moves, found, pending, best;
const records = new Map();

function draw(art) {
  return `<svg viewBox="0 0 64 64" aria-hidden="true" fill="none" stroke="#272341"
    stroke-width="3" stroke-linejoin="round" stroke-linecap="round">${art}</svg>`;
}

function start(count) {
  clearTimeout(pending);
  pending = first = null;
  size = count;
  moves = found = 0;
  best = records.get(size);
  try {
    best = best || Number(localStorage.getItem("documind.memory.best." + size));
  } catch { /* Storage can be blocked in an embedded browser. */ }
  $("best").textContent = best || "—";
  $("moves").textContent = "0";
  $("pairs").textContent = "0 / " + size;
  $("status").textContent = "New game. Find " + size + " pairs.";
  levels.forEach(button => button.setAttribute("aria-pressed", Number(button.dataset.pairs) === size));
  board.dataset.size = size;
  board.replaceChildren();
  const deck = pictures.slice(0, size).flatMap(picture => [picture, picture]);
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [deck[i], deck[j]] = [deck[j], deck[i]];
  }
  deck.forEach(([name, color, art], index) => {
    const card = document.createElement("button");
    card.className = "card";
    card.style.setProperty("--paper", color);
    card.innerHTML = `<span class="turn"><span class="face back">${draw(cover)}</span>
      <span class="face front">${draw(art)}</span></span>`;
    const entry = {card, name, label: "Card " + (index + 1)};
    hide(entry);
    card.onclick = () => flip(entry);
    board.append(card);
  });
}

function hide({card, label}) {
  card.classList.remove("open");
  card.removeAttribute("aria-disabled");
  card.setAttribute("aria-label", label + ", face down");
}

function flip(entry) {
  const {card, name, label} = entry;
  if (pending || card.classList.contains("open")) return;
  card.classList.add("open");
  card.setAttribute("aria-disabled", "true");
  card.setAttribute("aria-label", label + ", " + name);
  if (!first) {
    first = entry;
    $("status").textContent = name;
    return;
  }
  const previous = first;
  first = null;
  $("moves").textContent = ++moves;
  if (previous.name !== name) {
    $("status").textContent = name + ". No match.";
    pending = setTimeout(() => {
      hide(previous);
      hide(entry);
      pending = null;
    }, 850);
    return;
  }
  for (const item of [previous, entry]) {
    item.card.classList.add("matched");
    item.card.setAttribute("aria-label", item.label + ", " + name + ", matched");
    item.card.tabIndex = -1;
  }
  $("pairs").textContent = ++found + " / " + size;
  $("status").textContent = name + " matched. " + found + " of " + size + " pairs.";
  if (found === size) {
    const record = !best || moves < best;
    if (record) {
      records.set(size, moves);
      $("best").textContent = moves;
      try { localStorage.setItem("documind.memory.best." + size, moves); }
      catch { /* Keep the record in memory for this visit. */ }
    }
    $("score").textContent = size + " pairs in " + moves + " moves." + (record ? " New best!" : "");
    pending = setTimeout(() => {
      pending = null;
      result.showModal();
    }, 430);
  }
}

levels.forEach(button => button.onclick = () => {
  const count = Number(button.dataset.pairs);
  if (count !== size) start(count);
});
$("restart").onclick = () => start(size);
const result = document.querySelector("dialog");
$("view").onclick = () => result.close();
$("again").onclick = () => {
  result.close();
  start(size);
  board.firstElementChild.focus();
};

// Only frame height is sent to Streamlit. Card interactions never rerun Python.
function send(type, data) {
  parent.postMessage({isStreamlitMessage:true, type, ...data}, "*");
}
const games = document.querySelectorAll("nav button");
for (const button of games) {
  button.onclick = () => {
    if (button.getAttribute("aria-pressed") === "true") return;
    for (const tab of games) {
      const section = $(tab.getAttribute("aria-controls"));
      if (!section.hidden) section.dispatchEvent(new Event("leave-game"));
      tab.setAttribute("aria-pressed", tab === button);
      section.hidden = tab !== button;
    }
  };
}
start(6);
send("streamlit:componentReady", {apiVersion:1});
new ResizeObserver(([entry]) => {
  send("streamlit:setFrameHeight", {height:Math.ceil(entry.target.getBoundingClientRect().height)});
}).observe(document.querySelector("main"));

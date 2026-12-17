(() => {
  "use strict";
  const saveKey = "documind.cafe.v1";
  let saved;
  try { saved = JSON.parse(localStorage.getItem(saveKey)); } catch { /* Local storage may be blocked. */ }
  const shift = new CafeShift(saved || {});
  let audio, sound = false, paused = false, frame, last, messageUntil = 0;
  const stations = [], seats = [];
  const guests = $("guests"), kitchen = $("stations");
  const panel = $("panel");

  function save() {
    try { localStorage.setItem(saveKey, JSON.stringify(shift.progress)); }
    catch { $("hint").textContent = "Storage unavailable. Progress lasts for this visit."; }
  }

  function tone(hz, delay = 0) {
    if (!sound) return;
    const start = audio.currentTime + delay;
    const note = audio.createOscillator(), volume = audio.createGain();
    note.frequency.value = hz;
    volume.gain.setValueAtTime(.001, start);
    volume.gain.exponentialRampToValueAtTime(.08, start + .015);
    volume.gain.exponentialRampToValueAtTime(.001, start + .21);
    note.connect(volume).connect(audio.destination);
    note.start(start);
    note.stop(start + .23);
  }

  $("sound").onclick = () => {
    try {
      audio ||= new AudioContext();
      audio.resume();
      sound = !sound;
      $("sound").setAttribute("aria-pressed", sound);
      tone(660);
    } catch { $("sound").hidden = true; }
  };

  function say(message) {
    $("hint").textContent = message;
    messageUntil = shift.time - 2.3;
  }

  function header() {
    $("day").textContent = "Day " + shift.day;
    $("goal").textContent = shift.served + " / " + shift.goal + " served";
    $("served").style.transform = `scaleX(${Math.min(1, shift.served / shift.goal)})`;
    $("cash").textContent = shift.coins + shift.earned;
    $("streak").textContent = shift.combo ? `${shift.combo} combo · ${shift.multiplier}×` : "";
  }

  function createButton(parent, label, click) {
    const button = document.createElement("button");
    button.textContent = label;
    button.onclick = click;
    parent.append(button);
    return button;
  }

  function setup() {
    kitchen.replaceChildren();
    guests.replaceChildren();
    seats.length = stations.length = 0;
    shift.menu.forEach((dish, i) => {
      const button = createButton(kitchen, "", () => {
        if (paused || !shift.cook(i)) return;
        tone(350);
        drawStations();
      });
      button.className = "dish";
      button.innerHTML = dishArt(i) + '<span class="label"><i></i><span></span></span>';
      stations.push({button, bar:button.querySelector("i"), label:button.querySelector(".label span")});
    });
    for (let i = 0; i < 3; i++) {
      const slot = document.createElement("div");
      slot.className = "seat";
      guests.append(slot);
      seats.push({slot});
    }
    $("cafe-controls").hidden = shift.open;
    $("cafe-pause").hidden = !shift.open;
    $("timer").textContent = "0:45";
    header();
    drawStations();
    drawGuests();
  }

  function drawStations() {
    stations.forEach((station, i) => {
      const item = shift.cooks[i];
      const state = !item ? "idle" : item.left ? "cooking" : "ready";
      if (state === "cooking") station.bar.style.transform = `scaleX(${1-item.left/item.duration})`;
      if (station.state === state) return;
      station.state = state;
      const name = CafeShift.menu[i].name;
      station.button.disabled = !shift.open || !!item;
      station.button.className = "dish " + state;
      station.label.textContent = state === "ready" ? "Ready ✓" : name;
      station.button.setAttribute("aria-label", name + ", " + state);
      if (state !== "cooking") station.bar.style.transform = "scaleX(0)";
      if (state === "ready") tone(800);
    });
  }

  function serve(i) {
    if (paused) return;
    const amount = shift.serve(i);
    if (!amount) return;
    tone(660);
    tone(980, .09);
    const effect = document.createElement("span");
    effect.className = "coins-up";
    effect.textContent = "+" + amount;
    seats[i].slot.append(effect);
    setTimeout(() => effect.remove(), 850);
    if (shift.served === shift.goal) say("Goal reached! Keep serving for more coins.");
    else if (shift.combo % 3 === 0 && shift.combo <= 6) say(shift.multiplier + "× combo bonus!");
    drawGuests();
    drawStations();
    header();
  }

  function drawGuests() {
    seats.forEach((seat, i) => {
      const guest = shift.open ? shift.customers[i] : {id:i, food:i};
      if (guest?.id !== seat.id) {
        if (seat.button) {
          const leaving = seat.button;
          leaving.disabled = true;
          leaving.setAttribute("aria-hidden", "true");
          leaving.className = "customer leaving";
          setTimeout(() => leaving.remove(), 360);
          seat.button = null;
        }
        seat.id = guest?.id;
        seat.ready = null;
        if (!guest) return;
        const button = createButton(seat.slot, "", () => serve(i));
        button.className = "customer" + (shift.open ? " enter" : "");
        button.innerHTML = `<span class="order">${dishArt(guest.food)}<span></span><span class="track"><i></i></span></span>${catArt(guest.id)}`;
        seat.button = button;
        seat.label = button.querySelector(".order span");
        seat.bar = button.querySelector("i");
        seat.bar.parentElement.hidden = !shift.open;
      }
      if (!guest) return;
      const ready = shift.cooks[guest.food]?.left === 0;
      if (seat.ready !== ready) {
        seat.ready = ready;
        const name = CafeShift.menu[guest.food].name;
        seat.label.textContent = ready ? "Serve" : name;
        seat.button.disabled = !ready;
        seat.button.setAttribute("aria-label", (ready ? "Serve " : "Waiting for ") + name + " at seat " + (i+1));
      }
      if (shift.open) {
        const fraction = guest.left / guest.patience;
        seat.bar.style.transform = `scaleX(${fraction})`;
        seat.bar.style.background = fraction < .3 ? "#f57965" : "#48b591";
      }
    });
  }

  const outsidePanel = [$("cafe").querySelector("header"), guests, kitchen, $("cafe-controls")];
  function show(title, details, actions) {
    $("panel-title").textContent = title;
    $("details").textContent = details;
    $("actions").replaceChildren();
    for (const [label, click] of actions) createButton($("actions"), label, click);
    $("actions").lastElementChild.className = "primary";
    panel.hidden = false;
    for (const el of outsidePanel) el.inert = true;
    $("cafe-controls").hidden = true;
    $("actions").lastElementChild.focus({preventScroll:true});
  }

  function close() {
    panel.hidden = true;
    for (const el of outsidePanel) el.inert = false;
    $("cafe-controls").hidden = shift.open;
  }

  function shop() {
    show("Upgrades", shift.coins + " coins available", [["Back", close], ["Open café →", start]]);
    for (const [key, item] of Object.entries(CafeShift.upgrades)) {
      const owned = shift.owned.has(key);
      const button = createButton($("details"), "", () => {
        if (!shift.buy(key)) return;
        tone(880);
        save();
        setup();
        shop();
      });
      button.disabled = owned || shift.coins < item.price;
      button.innerHTML = `<span>${item.name}<small>${item.benefit}</small></span><b>${owned ? "Owned" : item.price + ' <i class="coin"></i>'}</b>`;
    }
  }

  function lobby() {
    shift.reset();
    setup();
    $("hint").textContent = "Tap a dish to prepare it, then tap the waiting cat to serve.";
  }

  function finish(result) {
    const {earned, served, missed} = shift;
    const title = result.passed ? "Day complete!" : "Closing time";
    tone(result.passed ? 784 : 330);
    lobby();
    save();
    show(title, `${served} served · ${missed} left · +${earned} coins` +
      (result.passed ? " · +20 goal bonus" : ". Keep your earnings and try again."),
      [["Upgrades", shop], [result.passed ? "Day " + shift.day + " →" : "Try again", start]]);
  }

  function update(now) {
    if (!shift.open || paused) return;
    const missed = shift.missed, rush = shift.rush;
    const result = shift.tick(Math.max(0, (now-last)/1000));
    last = now;
    if (result) return finish(result);
    const clock = "0:" + String(Math.ceil(shift.time)).padStart(2,"0");
    if ($("timer").textContent !== clock) $("timer").textContent = clock;
    if (shift.missed !== missed) {
      say("A guest left. Start a new combo!");
      header();
      tone(175);
    }
    if (!rush && shift.rush) say("Lunch rush! Guests arrive faster.");
    drawStations();
    drawGuests();
    if (shift.time <= messageUntil) {
      const ready = seats.some(s => s.id != null && s.ready);
      const tip = ready ? "Tap the green order to serve." : shift.rush ? "Lunch rush! Keep cooking." : "Tap the dish shown above each cat.";
      if ($("hint").textContent !== tip) $("hint").textContent = tip;
    }
    frame = requestAnimationFrame(update);
  }

  function resume() {
    close();
    paused = false;
    last = performance.now();
    frame = requestAnimationFrame(update);
  }

  function start() {
    if (shift.open) return;
    shift.start();
    setup();
    say("Start with coffee. Tap the cup on the counter.");
    tone(520);
    resume();
  }

  function pause() {
    if (!shift.open || paused) return;
    paused = true;
    cancelAnimationFrame(frame);
    show("Café paused", "Your orders are on hold.", [["Resume →", resume]]);
  }

  $("open-day").onclick = start;
  $("upgrades").onclick = shop;
  $("cafe-pause").onclick = pause;
  $("cafe").addEventListener("leave-game", pause);
  window.addEventListener("blur", pause);
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  document.addEventListener("keydown", e => {
    if ($("cafe").hidden || e.key !== "Escape") return;
    if (!shift.open) close();
    else if (paused) resume();
    else pause();
  });
  lobby();
})();

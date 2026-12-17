(() => {
  const field = $("field"), scene = $("scene"), player = $("player");
  const duration = 45;
  const recordKey = "documind.dash.best";
  const keys = new Set();
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const colors = ["#ff9073", "#7ad8b7", "#ffd360", "#9f8aff"];
  const tutorial = ["book", "book", "ink", "book", "star", "ink"];
  let width, x, target, pointer, phase = "ready", frame, last;
  let elapsed = 0, next, spawned = 0, points, lives, streak, shield, invincible, bounce = 0;
  let drops = [], effects = [];
  let best = 0;
  try { best = Number(localStorage.getItem(recordKey)) || 0; } catch { /* Session only. */ }
  $("high").textContent = best;

  function node(type, attributes, parent) {
    const el = document.createElementNS(scene.namespaceURI, type);
    for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, value);
    parent.append(el);
    return el;
  }

  const clamp = (value, margin) => Math.max(margin, Math.min(width - margin, value));
  function drawCat(velocity = 0) {
    player.setAttribute("transform", `translate(${x} 371)`);
    player.setAttribute("opacity", invincible > 0 ? .65 : 1);
    $("bubble").setAttribute("visibility", shield ? "visible" : "hidden");
    const lean = Math.sign(velocity);
    $("eyes").setAttribute("transform", `translate(${lean * 2} 0)`);
    if (!reduceMotion.matches) {
      const hop = lean ? Math.abs(Math.sin(elapsed * 18)) * 5 : 0;
      $("cat").setAttribute("transform", `translate(0 ${-hop - bounce * 50}) rotate(${lean * 6})`);
      $("tail").setAttribute("transform", `rotate(${10 * Math.sin(elapsed * 6)} -16 -10)`);
    }
  }

  function renderDrop(item) {
    const tilt = reduceMotion.matches ? 0 : 14 * Math.sin(item.y / 50 + item.x);
    item.el.setAttribute("transform", `translate(${item.x} ${item.y}) rotate(${tilt})`);
  }

  function drop(kind, pos, y = -24) {
    const color = colors[(phase === "ready" ? drops.length : spawned) % colors.length];
    const el = node("use", {href:"#"+kind, color}, $("drops"));
    const item = {el, kind, x:clamp(pos, 26), y};
    drops.push(item);
    renderDrop(item);
  }

  function resize() {
    if (!scene.clientWidth || !scene.clientHeight) return;
    const old = width;
    width = 400 * scene.clientWidth / scene.clientHeight;
    scene.setAttribute("viewBox", `0 0 ${width} 400`);
    x = clamp(old ? x * width / old : width / 2, 48);
    target = x;
    for (const item of drops) {
      item.x = clamp(item.x * width / old, 26);
      renderDrop(item);
    }
    if (phase === "ready" && !drops.length) {
      drop("book", width * .17, 81);
      drop("star", width * .79, 63);
      drop("ink", width * .86, 250);
      drop("book", width * .21, 223);
    }
    drawCat();
  }

  function stats() {
    $("points").textContent = points;
    $("high").textContent = best;
    $("lives").innerHTML = "♥".repeat(lives) + "<span>" + "♥".repeat(3-lives) + "</span>";
    $("lives").setAttribute("aria-label", lives + " lives");
    $("combo").textContent = (shield ? "Shield on · " : "") +
      (streak ? `${streak} caught · ${multiplier()}× points` : "Chain catches for up to 3× points");
  }

  function stopInput() {
    keys.clear();
    pointer = null;
    target = x;
  }

  function showPrompt(title, action, subtitle = "") {
    cancelAnimationFrame(frame);
    stopInput();
    $("pause").disabled = true;
    $("outcome").textContent = title;
    if (subtitle) {
      const detail = document.createElement("small");
      detail.textContent = subtitle;
      $("outcome").append(detail);
    }
    $("run").innerHTML = action + " <span>→</span>";
    $("prompt").hidden = false;
  }

  function pause() {
    if (phase !== "playing") return;
    phase = "paused";
    showPrompt("Paused", "Resume");
  }

  function finish() {
    phase = "over";
    const record = points > best;
    if (record) {
      best = points;
      try { localStorage.setItem(recordKey, best); } catch { /* Session only. */ }
    }
    stats();
    showPrompt(lives ? "Time’s up!" : "Out of lives!", "Play again",
      points + " points" + (record ? " · New best!" : ""));
    $("run").focus({preventScroll:true});
  }

  function startRun() {
    if (phase === "playing") return;
    if (phase !== "paused") {
      $("drops").replaceChildren();
      $("effects").replaceChildren();
      drops = [];
      effects = [];
      elapsed = spawned = points = streak = invincible = bounce = 0;
      next = 0;
      shield = false;
      lives = 3;
      x = target = width / 2;
      $("clock").textContent = "0:45";
      $("dash-status").textContent = "New run. 3 lives.";
      stats();
    }
    phase = "playing";
    $("prompt").hidden = true;
    $("outcome").replaceChildren();
    $("pause").disabled = false;
    last = performance.now();
    frame = requestAnimationFrame(step);
  }

  const multiplier = () => Math.min(3, 1 + Math.floor(streak / 3));
  function collect(item) {
    let message;
    if (item.kind === "ink") {
      if (invincible > 0) return;
      if (shield) {
        shield = false;
        message = "Blocked!";
      } else {
        lives--;
        streak = 0;
        message = "−1 ♥";
      }
      invincible = 1;
    } else if (item.kind === "star") {
      message = shield ? "+30" : "Shield!";
      if (shield) points += 30;
      shield = true;
    } else {
      streak++;
      const reward = 10 * multiplier();
      points += reward;
      message = "+" + reward;
      bounce = .14;
    }
    const el = node("text", {x:clamp(x,55), y:267, fill:"#272341", stroke:"#fff8de",
      "stroke-width":5, "paint-order":"stroke", "text-anchor":"middle",
      "font-size":23, "font-weight":800}, $("effects"));
    el.textContent = message;
    effects.push({el, age:0});
    $("dash-status").textContent = message + " Score " + points + ". Lives " + lives;
    stats();
  }

  function spawn() {
    const roll = Math.random();
    const kind = tutorial[spawned] || (roll < .30 ? "ink" : roll < .39 ? "star" : "book");
    const previous = drops[drops.length - 1];
    let pos = spawned === 0 ? width / 2 : 44 + Math.random() * (width - 88);
    // Keep successive catches reachable even as the pace picks up.
    if (previous) {
      const span = width * .42;
      pos = Math.max(previous.x - span, Math.min(previous.x + span, pos));
    }
    drop(kind, pos);
    spawned++;
    next += .86 - .43 * elapsed / duration;
  }

  function step(now) {
    if (phase !== "playing") return;
    const dt = Math.min(.1, (now - last) / 1000);
    last = now;
    elapsed = Math.min(duration, elapsed + dt);
    const clock = "0:" + String(Math.ceil(duration - elapsed)).padStart(2, "0");
    if ($("clock").textContent !== clock) $("clock").textContent = clock;
    if (elapsed >= duration) return finish();
    invincible = Math.max(0, invincible - dt);
    bounce = Math.max(0, bounce - dt);
    if (elapsed >= next) spawn();
    const direction = Number(keys.has("ArrowRight")) - Number(keys.has("ArrowLeft"));
    const distance = width * 1.3 * dt;
    if (direction) target = x + direction * distance;
    const old = x;
    x = clamp(x + Math.min(distance, Math.max(-distance, target - x)), 48);
    for (let i = drops.length - 1; i >= 0; i--) {
      const item = drops[i];
      item.y += dt * (155 + elapsed * 3.4);
      const hit = item.y >= 282 && item.y <= 356 && Math.abs(x - item.x) <= 45;
      if (hit || item.y > 391) {
        if (hit) collect(item);
        else if (item.kind === "book") { streak = 0; stats(); }
        item.el.remove();
        drops.splice(i, 1);
        if (!lives) return finish();
      } else renderDrop(item);
    }
    drawCat(x - old);
    effects = effects.filter(effect => {
      effect.age += dt;
      if (effect.age >= .65) { effect.el.remove(); return false; }
      if (!reduceMotion.matches) effect.el.setAttribute("y", 267 - effect.age * 75);
      effect.el.setAttribute("opacity", Math.min(1, (.65 - effect.age) * 4));
      return true;
    });
    frame = requestAnimationFrame(step);
  }

  function aim(event) {
    const bounds = scene.getBoundingClientRect();
    target = clamp(width * (event.clientX - bounds.left) / bounds.width, 48);
  }
  field.onpointerdown = event => {
    if (phase !== "playing" || !event.isPrimary) return;
    pointer = event.pointerId;
    field.setPointerCapture(pointer);
    aim(event);
  };
  field.onpointermove = event => { if (event.pointerId === pointer) aim(event); };
  field.onlostpointercapture = () => { pointer = null; };
  window.addEventListener("keydown", event => {
    if ($("dash").hidden || phase !== "playing") return;
    if (event.key === "Escape") pause();
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      keys.add(event.key);
    }
  });
  window.addEventListener("keyup", event => keys.delete(event.key));
  window.addEventListener("blur", pause);
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  $("pause").onclick = pause;
  $("run").onclick = startRun;
  const games = document.querySelectorAll("nav button");
  for (const button of games) {
    button.onclick = () => {
      if (button.getAttribute("aria-pressed") === "true") return;
      pause();
      for (const tab of games) {
        tab.setAttribute("aria-pressed", tab === button);
        $(tab.getAttribute("aria-controls")).hidden = tab !== button;
      }
      if (!$("dash").hidden) resize();
    };
  }
  new ResizeObserver(resize).observe(scene);
})();

// Run with node --test test_cafe.js. No browser, cloud account or API keys needed.
const test = require("node:test");
const assert = require("node:assert/strict");
const CafeShift = require("./memory_match/cafe-engine");

test("orders require a prepared dish, consume it once and expire", () => {
  const game = new CafeShift();
  game.start();
  assert.equal(game.serve(0), 0);
  assert.ok(game.cook(0));
  assert.equal(game.cook(0), false);
  game.tick(1);
  assert.equal(game.serve(0), 0);
  game.tick(.5);
  assert.equal(game.serve(0), 6);
  assert.equal(game.serve(0), 0);
  game.tick(4);
  game.tick(17);
  assert.ok(game.missed > 0);
  assert.equal(game.combo, 0);
  assert.ok(game.rush);
  assert.deepEqual(game.tick(30), {passed:false, bonus:0});
  assert.equal(game.coins, 6);
  assert.equal(game.day, 1);
  game.tick(1);
  assert.equal(game.coins, 6);
});

test("combo, daily target, equipment and saved progress", () => {
  const game = new CafeShift({}, () => 0);
  assert.equal(game.buy("sundae"), false);
  game.start();
  for (let i = 0; i < 60; i++) {
    for (const guest of game.customers) if (guest) game.cook(guest.food);
    game.tick(.5);
    for (let j = 0; j < 3; j++) game.serve(j);
  }
  assert.ok(game.served >= game.goal);
  assert.equal(game.multiplier, 3);
  assert.deepEqual(game.tick(15), {passed:true, bonus:20});
  assert.equal(game.day, 2);
  assert.equal(game.coins, game.earned + 20);
  for (const key of ["sundae", "kitchen", "seats"]) {
    assert.ok(game.buy(key));
    assert.equal(game.buy(key), false);
  }
  const next = new CafeShift(JSON.parse(JSON.stringify(game.progress)));
  assert.deepEqual(next.progress, game.progress);
  next.start();
  assert.equal(next.menu.length, 4);
  assert.equal(next.customers[0].patience, 20);
  assert.ok(next.cook(3));
  assert.ok(next.cooks[3].duration < 1.6);
});

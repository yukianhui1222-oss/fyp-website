"use strict";

// Game time advances only while the café is open. All times are in seconds.
class CafeShift {
  static menu = [
    {name:"Coffee", prep:1.4, price:6},
    {name:"Burger", prep:2.4, price:10},
    {name:"Cake", prep:1.9, price:8},
    {name:"Sundae", prep:1.6, price:14}
  ];
  static upgrades = {
    kitchen: {name:"Quick kitchen", price:45, benefit:"Cook 35% faster"},
    seats: {name:"Cozy seats", price:60, benefit:"Guests wait 5s longer"},
    sundae: {name:"Sundae bar", price:75, benefit:"Unlock a 14-coin dessert"}
  };
  constructor(saved = {}, random = Math.random) {
    const valid = n => Number.isSafeInteger(n) && n >= 0;
    this.day = valid(saved.day) && saved.day > 0 ? saved.day : 1;
    this.coins = valid(saved.coins) ? saved.coins : 0;
    const owned = Array.isArray(saved.owned) ? saved.owned : [];
    this.owned = new Set(owned.filter(k => Object.hasOwn(CafeShift.upgrades, k)));
    this.random = random;
    this.open = false;
    this.reset();
  }

  get goal() { return Math.min(15, 5 + this.day); }
  get rush() { return this.time <= 24 && this.time > 12; }
  get menu() { return CafeShift.menu.slice(0, this.owned.has("sundae") ? 4 : 3); }
  get progress() { return {day:this.day, coins:this.coins, owned:[...this.owned]}; }
  get multiplier() { return Math.min(3, 1 + Math.floor(this.combo / 3)); }

  buy(key) {
    const upgrade = CafeShift.upgrades[key];
    if (this.open || !upgrade || this.owned.has(key) || this.coins < upgrade.price) return false;
    this.coins -= upgrade.price;
    this.owned.add(key);
    return true;
  }

  reset() {
    this.time = 45;
    this.combo = this.earned = this.served = this.missed = 0;
    this.cooks = this.menu.map(() => null);
    this.customers = [null, null, null];
    this.wait = [0, 2.6, 5.2];
    this.arrivals = 0;
  }

  start() {
    this.reset();
    this.open = true;
    this.tick(0);
  }

  arrive(i) {
    const n = this.arrivals++;
    const food = n < this.menu.length ? n : Math.floor(this.random() * this.menu.length);
    const patience = Math.max(9, 17 - this.day) + (this.owned.has("seats") ? 5 : 0);
    this.customers[i] = {id:n, food, patience, left:patience};
  }

  leave(i) {
    this.customers[i] = null;
    this.wait[i] = this.rush ? .75 : Math.max(1.6, 4.4 - this.day * .35) + this.random();
  }

  cook(food) {
    if (!this.open || !this.menu[food] || this.cooks[food]) return false;
    const duration = this.menu[food].prep * (this.owned.has("kitchen") ? .65 : 1);
    this.cooks[food] = {duration, left:duration};
    return true;
  }

  serve(i) {
    const guest = this.customers[i];
    if (!this.open || !guest || this.cooks[guest.food]?.left !== 0) return 0;
    this.cooks[guest.food] = null;
    this.served++;
    this.combo++;
    const amount = this.menu[guest.food].price * this.multiplier;
    this.earned += amount;
    this.leave(i);
    return amount;
  }

  tick(seconds) {
    if (!this.open) return;
    this.time = Math.max(0, this.time - seconds);
    if (this.time === 0) {
      this.open = false;
      const passed = this.served >= this.goal;
      const bonus = passed ? 20 : 0;
      this.coins += this.earned + bonus;
      if (passed) this.day++;
      return {passed, bonus};
    }
    for (const dish of this.cooks) {
      if (dish) dish.left = Math.max(0, dish.left - seconds);
    }
    for (let i = 0; i < this.customers.length; i++) {
      const guest = this.customers[i];
      if (!guest) {
        this.wait[i] -= seconds;
        if (this.wait[i] <= 0) this.arrive(i);
      } else if ((guest.left -= seconds) <= 0) {
        this.missed++;
        this.combo = 0;
        this.leave(i);
      }
    }
  }
}

if (typeof module !== "undefined") module.exports = CafeShift;

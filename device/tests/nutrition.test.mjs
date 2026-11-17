import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { buildMenu, eligibleRecipes, replacements } from "../web/nutrition.mjs";
const recipes = JSON.parse(
  fs.readFileSync(new URL("../web/recipes.json", import.meta.url)),
);
const program = {
  id: "p1",
  version: 1,
  starts_on: "2026-11-16",
  weeks: Array.from({ length: 8 }, () => ({
    plan: { days: [{ weekday: 0 }, { weekday: 2 }, { weekday: 4 }] },
  })),
};
test("all supported diets/goals yield seven days and three compatible meals", () => {
  for (const diet of ["general", "vegan", "lactosefree"])
    for (const goal of ["lose", "maintain", "gain"]) {
      const prefs = { diet, goal, excluded: "", target: null };
      const allowed = new Set(eligibleRecipes(recipes, prefs).map((r) => r.id));
      const menus = [0, 1, 2].map((v) =>
        buildMenu(recipes, prefs, program, "2026-11-16", 44, v),
      );
      for (const menu of menus) {
        assert.equal(menu.days.length, 7);
        assert.equal(menu.program_version, 1);
        for (const day of menu.days) {
          assert.equal(day.meals.length, 3);
          assert.equal(new Set(day.meals).size, 3);
          assert.ok(day.meals.every((id) => allowed.has(id)));
        }
        assert.equal(menu.days.filter((d) => d.training).length, 3);
      }
      assert.equal(new Set(menus.map((m) => JSON.stringify(m.days))).size, 3);
    }
});
test("ingredient exclusions, compatible replacements and short pools are explicit", () => {
  const prefs = {
    diet: "general",
    goal: "maintain",
    excluded: "ton, Ciuperci",
    target: 2000,
  };
  assert.ok(
    eligibleRecipes(recipes, prefs).every(
      (r) => !/(ton|ciuperci)/i.test(r.ingredients + " " + r.name),
    ),
  );
  const menu = buildMenu(recipes, prefs, program, "2026-11-16", 4);
  const alternatives = replacements(recipes, prefs, 0, menu.days[0].meals[0]);
  assert.ok(alternatives.length);
  assert.ok(alternatives.every((r) => r.id !== menu.days[0].meals[0]));
  assert.throws(
    () =>
      buildMenu(
        recipes.filter((r) => r.id === 41),
        { diet: "vegan", goal: "lose", excluded: "" },
        program,
        "2026-11-16",
      ),
    /suficiente/,
  );
  assert.throws(() => buildMenu(recipes, prefs, null, "2026-11-16"), /program/);
});
test("program version and actual training dates are reflected without editing prior menu", () => {
  const prefs = {
    diet: "general",
    goal: "maintain",
    excluded: "",
    target: null,
  };
  const old = buildMenu(recipes, prefs, program, "2026-11-16", 4);
  const snapshot = structuredClone(old);
  const changed = structuredClone(program);
  changed.version = 2;
  changed.weeks[0].plan.days = [{ weekday: 1 }, { weekday: 3 }];
  const menu = buildMenu(recipes, prefs, changed, "2026-11-16", 4);
  assert.equal(menu.program_version, 2);
  assert.equal(menu.days.filter((d) => d.training).length, 2);
  assert.deepEqual(old, snapshot);
  const after = buildMenu(recipes, prefs, program, "2027-03-01", 4);
  assert.ok(after.days.every((d) => !d.training));
});

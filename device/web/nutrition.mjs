export const dietNames = {
  general: "Fără restricții",
  vegan: "Vegan",
  lactosefree: "Fără lactoză",
};
export const nutritionGoals = {
  lose: "Scădere în greutate",
  maintain: "Menținere",
  gain: "Creștere în greutate",
};
export const mealNames = ["Mic dejun", "Prânz", "Cină"];
const breakfast = new Set([
  1, 2, 3, 4, 5, 21, 22, 23, 24, 25, 40, 41, 49, 50, 55, 58, 59, 62, 66, 67, 69,
  72, 74, 76, 78,
]);
const normalize = (s) =>
  s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
export function eligibleRecipes(recipes, prefs) {
  const excluded = (prefs.excluded || "")
    .split(",")
    .map((s) => normalize(s.trim()))
    .filter(Boolean);
  return recipes.filter(
    (r) =>
      (prefs.diet === "general" ||
        r.diet === prefs.diet ||
        (prefs.diet === "lactosefree" && r.diet === "vegan")) &&
      (prefs.goal === "maintain" || r.goal === prefs.goal) &&
      !excluded.some((s) =>
        normalize(r.ingredients + " " + r.name).includes(s),
      ),
  );
}
function rng(seed) {
  let n = seed >>> 0;
  return () => {
    n = (Math.imul(n, 1664525) + 1013904223) >>> 0;
    return n / 4294967296;
  };
}
export function buildMenu(
  recipes,
  prefs,
  program,
  start,
  seed = 1,
  variant = 0,
) {
  if (!program) throw Error("Alege întâi un program de antrenament.");
  const pool = eligibleRecipes(recipes, prefs),
    mornings = pool.filter((r) => breakfast.has(r.id)),
    mains = pool.filter((r) => !breakfast.has(r.id));
  if (!mornings.length || mains.length < 2)
    throw Error(
      "Nu sunt suficiente rețete compatibile. Revizuiește preferințele sau ingredientele excluse.",
    );
  const random = rng(seed + variant * 7919),
    used = new Map(),
    days = [];
  const startDate = new Date(start + "T12:00:00");
  for (let d = 0; d < 7; d++) {
    const date = new Date(startDate);
    date.setDate(date.getDate() + d);
    const dateText = localDate(date);
    const weekday = (date.getDay() + 6) % 7;
    const offset = Math.floor(
      (new Date(dateText + "T12:00:00") -
        new Date(program.starts_on + "T12:00:00")) /
        86400000,
    );
    const week = Math.floor(offset / 7) + 1;
    const training =
      week >= 1 &&
      week <= 8 &&
      program.weeks[week - 1].plan.days.some((day) => day.weekday === weekday);
    const meals = [];
    for (let m = 0; m < 3; m++) {
      const candidates = (m === 0 ? mornings : mains).filter(
        (r) => !meals.includes(r.id),
      );
      const target = prefs.target ? prefs.target * [0.25, 0.4, 0.35][m] : null;
      const ranked = candidates
        .map((r) => ({
          r,
          score:
            (used.get(r.id) || 0) * 3 +
            random() * 2 +
            (target
              ? Math.abs(r.kcal - target) / target
              : training && m === 1
                ? ((Math.max(...mains.map((x) => x.kcal)) - r.kcal) /
                    Math.max(...mains.map((x) => x.kcal))) *
                  1.5
                : 0),
        }))
        .sort((a, b) => a.score - b.score);
      const chosen = ranked[0].r;
      meals.push(chosen.id);
      used.set(chosen.id, (used.get(chosen.id) || 0) + 1);
    }
    days.push({ date: dateText, training, meals });
  }
  return {
    id: crypto.randomUUID(),
    program_id: program.id,
    program_version: program.version,
    prefs: structuredClone(prefs),
    starts_on: start,
    days,
    created_on: localDate(new Date()),
  };
}
export function replacements(recipes, prefs, meal, currentId) {
  const pool = eligibleRecipes(recipes, prefs);
  return pool.filter(
    (r) =>
      r.id !== currentId &&
      (meal === 0 ? breakfast.has(r.id) : !breakfast.has(r.id)),
  );
}
export function localDate(date = new Date()) {
  const offset = date.getTimezoneOffset();
  return new Date(date.getTime() - offset * 60000).toISOString().slice(0, 10);
}

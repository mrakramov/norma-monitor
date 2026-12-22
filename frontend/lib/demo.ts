// Demo mode: a static build for GitHub Pages with no backend. The data
// comes from public/demo/*.json, exported by `python -m app.cli export-demo`.

export const DEMO = process.env.NEXT_PUBLIC_DEMO === "1";
export const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || "";

const CYR: Record<string, string> = {
  а: "a", б: "b", в: "v", г: "g", ғ: "g", д: "d", е: "e", ё: "yo", ж: "j", з: "z", и: "i", й: "y",
  к: "k", қ: "q", л: "l", м: "m", н: "n", о: "o", ў: "o", п: "p", р: "r", с: "s", т: "t", у: "u",
  ф: "f", х: "x", ҳ: "h", ц: "ts", ч: "ch", ш: "sh", щ: "sh", ъ: "", ы: "i", ь: "", э: "e", ю: "yu", я: "ya",
};
const VOWELS = new Set("аеёиоуўэюя");

/** Same canonical Latin form as the backend (app/text/translit.py). */
export function canonical(text: string): string {
  let out = "";
  let prev = "";
  for (const ch of text.toLowerCase()) {
    if (ch === "е" && (!prev || !/\p{L}/u.test(prev) || VOWELS.has(prev))) out += "ye";
    else out += CYR[ch] ?? ch;
    prev = ch;
  }
  return out.replace(/['ʻʼ‘’`´]/g, "").replace(/\s+/g, " ").trim();
}

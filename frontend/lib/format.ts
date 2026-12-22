const MONTHS = [
  "январь", "февраль", "март", "апрель", "май", "июнь",
  "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь",
];

/** "2026-12-15" -> "2026 йил 15 декабрь" */
export function uzDate(iso: string | null | undefined): string {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  if (!y || !m || !d) return "";
  return `${y} йил ${d} ${MONTHS[m - 1]}`;
}

/** "2026-12-15" -> "15.12.2026" */
export function shortDate(iso: string | null | undefined): string {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  return `${d}.${m}.${y}`;
}

export function daysLeft(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const end = new Date(`${iso.slice(0, 10)}T23:59:59`);
  return Math.ceil((end.getTime() - Date.now()) / 86_400_000);
}

export const ROUTE_LABEL = { ADOPTED: "Қабул қилинган", DRAFT: "Лойиҳа" } as const;

export const PASSPORT_LABELS: Record<string, string> = {
  hujjat: "Ҳужжат",
  sana: "Сана",
  kuchga_kirish: "Кучга кириш",
  soha: "Соҳа",
  tasir_darajasi: "Таъсир даражаси",
  manba: "Манба",
  oqilgan_hajm: "Ўқилган ҳажм",
  holat: "Хулоса ҳолати",
  ishlab_chiquvchi: "Ишлаб чиқувчи",
  muhokama: "Муҳокама муддати",
  taklif_kuchga_kirish: "Таклиф этилаётган кучга кириш",
  dastlabki_baho: "Дастлабки баҳо",
};

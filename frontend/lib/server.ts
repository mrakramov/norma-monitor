// Server-side fetch for public pages (rendered on the Next.js server).

const API_URL = process.env.API_URL || "http://localhost:8000";

export async function serverGet<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${API_URL}/api${path}`, { cache: "no-store" });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null; // backend down: pages show an empty state instead of crashing
  }
}

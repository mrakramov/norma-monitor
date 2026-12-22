// Server-side data for public pages: the backend API, or the bundled demo
// data when the site is built for GitHub Pages.
import { DEMO } from "./demo";
import { demoDocument } from "./demo-server";
import type { DocumentDetail } from "./types";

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

export async function getDocument(id: number): Promise<DocumentDetail | null> {
  if (DEMO) return demoDocument(id);
  return serverGet<DocumentDetail>(`/documents/${id}`);
}

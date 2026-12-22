// Server-side data for public pages: the backend API, or the bundled demo
// data when the site is built for GitHub Pages.
import { DEMO } from "./demo";
import { demoDocument, demoDocuments } from "./demo-server";
import type { DocumentCard, DocumentDetail, Page, Route } from "./types";

const API_URL = process.env.API_URL || "http://localhost:8000";

/** `revalidate` (seconds) caches the page on the server (ISR); without it every request is fresh. */
export async function serverGet<T>(path: string, revalidate?: number): Promise<T | null> {
  try {
    const init: RequestInit & { next?: { revalidate: number } } =
      revalidate === undefined ? { cache: "no-store" } : { next: { revalidate } };
    const res = await fetch(`${API_URL}/api${path}`, init);
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null; // backend down: pages show an empty state instead of crashing
  }
}

export async function getDocument(id: number): Promise<DocumentDetail | null> {
  if (DEMO) return demoDocument(id);
  // Document pages are cached for a minute: approved edits appear within 60 s.
  return serverGet<DocumentDetail>(`/documents/${id}`, 60);
}

/** Newest published documents, optionally of one route. null = backend unreachable. */
export async function getLatest(n: number, route?: Route): Promise<DocumentCard[] | null> {
  if (DEMO) return demoDocuments().filter((d) => !route || d.route === route).slice(0, n);
  const page = await serverGet<Page<DocumentCard>>(`/documents?page_size=${n}${route ? `&route=${route}` : ""}`);
  return page ? page.items : null;
}

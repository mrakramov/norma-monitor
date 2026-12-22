// Read the demo data at build time (static export for GitHub Pages).
import fs from "node:fs";
import path from "node:path";
import type { DocumentDetail } from "./types";

let cache: DocumentDetail[] | null = null;

export function demoDocuments(): DocumentDetail[] {
  if (!cache) {
    const file = path.join(process.cwd(), "public", "demo", "documents.json");
    cache = fs.existsSync(file) ? (JSON.parse(fs.readFileSync(file, "utf-8")) as DocumentDetail[]) : [];
  }
  return cache;
}

export function demoDocument(id: number): DocumentDetail | null {
  return demoDocuments().find((d) => d.id === id) ?? null;
}

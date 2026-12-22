// Line icons in the prototype's style (stroke 1.7, round caps).
type P = { className?: string };
const I = ({ d, className = "i" }: { d: React.ReactNode; className?: string }) => (
  <svg className={className} viewBox="0 0 24 24" aria-hidden="true">{d}</svg>
);

export const IconHome = (p: P) => <I {...p} d={<><path d="M3 10.5 12 3l9 7.5" /><path d="M5 9.5V21h14V9.5" /></>} />;
export const IconLayers = (p: P) => <I {...p} d={<><path d="m12 3 9 5-9 5-9-5 9-5Z" /><path d="m3 13 9 5 9-5" /></>} />;
export const IconTarget = (p: P) => <I {...p} d={<><circle cx="12" cy="12" r="8" /><circle cx="12" cy="12" r="3" /></>} />;
export const IconInbox = (p: P) => <I {...p} d={<><path d="M4 13h4l2 3h4l2-3h4" /><path d="M5 5h14l1 8v6H4v-6l1-8Z" /></>} />;
export const IconPlus = (p: P) => <I {...p} d={<><path d="M12 5v14M5 12h14" /></>} />;
export const IconFile = (p: P) => <I {...p} d={<><path d="M14 3H6v18h12V7l-4-4Z" /><path d="M14 3v4h4M9 13h6M9 17h6" /></>} />;
export const IconSearch = (p: P) => <I {...p} d={<><circle cx="11" cy="11" r="6.5" /><path d="m20 20-4.2-4.2" /></>} />;
export const IconLogout = (p: P) => <I {...p} d={<><path d="M14 4h5v16h-5" /><path d="M10 8l-4 4 4 4M6 12h10" /></>} />;
export const IconSun = (p: P) => (
  <I {...p} d={<><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></>} />
);
export const IconMoon = (p: P) => <I {...p} d={<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5Z" />} />;
export const IconMonitor = (p: P) => <I {...p} d={<><rect x="3" y="4" width="18" height="12" rx="2" /><path d="M8 20h8M12 16v4" /></>} />;
export const IconArrowLeft = (p: P) => <I {...p} d={<path d="M19 12H5m6-6-6 6 6 6" />} />;
export const IconArrowRight = (p: P) => <I {...p} d={<path d="M5 12h14m-6-6 6 6-6 6" />} />;
export const IconCopy = (p: P) => <I {...p} d={<><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V4H4v12h4" /></>} />;
export const IconGlobe = (p: P) => <I {...p} d={<><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c2.5 3 2.5 15 0 18M12 3c-2.5 3-2.5 15 0 18" /></>} />;

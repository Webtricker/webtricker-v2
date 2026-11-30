export type StudioOffice = {
  label: string;
  country?: string;
  locality?: string;
  streetAddress?: string;
  region?: string;
  postalCode?: string;
  addressText: string;
};

export type StudioSiteConfig = {
  brand?: { name?: string; sameAs?: string[] };
  contact?: { primaryEmail?: string; primaryPhone?: string; emails?: string[]; phones?: string[] };
  offices?: StudioOffice[];
  socialLinks?: { platform?: string; href?: string }[];
};

const base = () => process.env.NEXT_PUBLIC_BASE_URL;
/** Cache key changes with each deploy so CMS/image updates never wait on a stale data cache. */
const BUILD = (process.env.VERCEL_GIT_COMMIT_SHA || "dev").slice(0, 7);

async function getJson<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${base()}${path}${path.includes("?") ? "&" : "?"}b=${BUILD}`, { next: { revalidate: 300 } });
    if (!res.ok) return null;
    const json = await res.json();
    return (json?.data ?? null) as T | null;
  } catch {
    return null;
  }
}

export const getSiteConfig = () => getJson<StudioSiteConfig>("/api/site-config");

/** Small square logo mark (the five gems) from Settings > Logos. */
export const getSiteLogos = () =>
  getJson<{ smallLogo?: string }>("/api/settings/logos");

export type StudioLink = { label: string; href: string; isExternal?: boolean };
/** Menus come from the dashboard. Pricing is a built-in page, so it is added after Services unless already listed. */
const withPricing = (links: StudioLink[]): StudioLink[] => {
  if (links.some((l) => l.href === "/pricing")) return links;
  const after = links.findIndex((l) => l.href === "/services");
  const at = after === -1 ? links.length : after + 1;
  return [...links.slice(0, at), { label: "Pricing", href: "/pricing" }, ...links.slice(at)];
};

export const getNavLinks = async (): Promise<StudioLink[]> => {
  const d = await getJson<{ links?: StudioLink[] }>("/api/main-header");
  return withPricing(d?.links ?? []);
};

export type StudioFooter = {
  description?: string;
  pages?: { title?: string; links?: StudioLink[] };
};
export const getFooter = async (): Promise<StudioFooter> => {
  const footer = (await getJson<StudioFooter>("/api/footer")) ?? {};
  return { ...footer, pages: { ...footer.pages, links: withPricing(footer.pages?.links ?? []) } };
};

import { TAccessTokenData } from "@/types/authToken";
import { isTokenExpired } from "@/utils/validator";
import { jwtDecode } from "jwt-decode";
import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const authRoutes = ["/login"];
const protectedPrefix = "/settings";
const excludedPaths = ["/_next/static", "/_next/image", "/favicon.ico"];
const staticFileExtensions =
  /\.(svg|jpg|jpeg|png|gif|webp|css|js|json|ico|woff|woff2|ttf|eot)$/;

// Check if it's a static or excluded path
const isExcluded = (pathname: string) =>
  excludedPaths.some((path) => pathname.startsWith(path)) ||
  staticFileExtensions.test(pathname);

// Returns a clean blog slug: & → and, removes : ' , ... and any other non-slug chars
function cleanBlogSlug(slug: string): string {
  return slug
    .replace(/-?&-?/g, "-and-")    // -&- → -and-
    .toLowerCase()
    .replace(/[^a-z0-9-]/g, "")    // remove : ' , . and anything else non-slug
    .replace(/-{2,}/g, "-")         // collapse double hyphens
    .replace(/^-+|-+$/g, "");       // trim leading/trailing hyphens
}

// Old blog slugs (from Search Console) -> the post's current slug. Keys are already cleaned by cleanBlogSlug,
// so every raw or encoded variant (colon, apostrophe, &, trailing ...) lands on the current slug in one 301.
const LEGACY_BLOG_SLUGS: Record<string, string> = {
  "how-to-write-content-for-amazon-affiliate-site": "how-to-write-the-best-content-for-an-amazon-affiliate-site",
  "how-to-write-best-amazon-affiliate-content": "how-to-write-the-best-content-for-an-amazon-affiliate-site",
  "amazon-affiliate-marketing-beginners-guide": "introduction-to-amazon-affiliate-marketing-a-beginners-guide",
  "ppc-marketing-techniques-and-strategies": "ppc-marketing-techniques-and-strategies-a-complete-performance-guide",
  "yoast-seo-simplified-how-to-rank-higher-on-search-engine": "yoast-seo-simplified-a-complete-guide-to-higher-search-rankings",
  "learn-about-seo-services-introduction-and-more": "what-are-seo-services-business-guide",
  "web-for-marketing-your-complete-guide-to-reach-online-excellence": "web-for-marketing-your-complete-guide-to-online-excellence",
};

// Category archive ids are Mongo ObjectIds. Unknown or malformed ids get their 404 here: the page itself
// streams under the root loading boundary, so by the time it calls notFound() a 200 has already been sent.
const OBJECT_ID = /^[a-f\d]{24}$/i;
async function categoryMissing(id: string): Promise<boolean> {
  if (!OBJECT_ID.test(id)) return true;
  try {
    const res = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/api/categories/${id}`);
    if (!res.ok) return false; // API trouble: let the page decide rather than report the category as gone
    const data = await res.json();
    return !(data?.success && data.category?.name);
  } catch {
    return false;
  }
}

export async function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Skip excluded/static files
  if (isExcluded(pathname)) return NextResponse.next();

  if (pathname.startsWith("/category/")) {
    const id = pathname.slice("/category/".length);
    if (await categoryMissing(id)) {
      // Behind Nginx, X-Forwarded-Proto makes nextUrl https while the app itself listens on plain http.
      // Next only treats a rewrite as internal when the origins match, so force http here (otherwise it
      // tries to proxy https://localhost:3100 and fails with a 500).
      const url = request.nextUrl.clone();
      url.pathname = "/_not-found";
      url.protocol = "http:";
      return NextResponse.rewrite(url, { status: 404 });
    }
    return NextResponse.next();
  }

  // 301-redirect dirty blog slugs to their clean equivalents
  if (pathname.startsWith("/blog/")) {
    const rawSlug = pathname.slice("/blog/".length);
    // nextUrl.pathname is already decoded, but guard against double-encoding (and malformed % sequences)
    let decodedSlug = rawSlug;
    try {
      decodedSlug = decodeURIComponent(rawSlug);
    } catch {}
    const cleanSlug = cleanBlogSlug(decodedSlug);
    // Clean first, then map a retired slug to the current one, so the visitor gets a single hop.
    const target = LEGACY_BLOG_SLUGS[cleanSlug] ?? cleanSlug;
    if (target !== decodedSlug) {
      const url = request.nextUrl.clone();
      url.pathname = `/blog/${target}`;
      return NextResponse.redirect(url, { status: 301 });
    }
  }

  // Only protect `/settings` and anything that starts with `/settings/`
  const isProtected =
    pathname === protectedPrefix || pathname.startsWith(protectedPrefix + "/");

  // If route is not protected and not /login, allow access
  if (!isProtected && !authRoutes.includes(pathname))
    return NextResponse.next();

  const accessToken = request.cookies.get("accessToken")?.value;

  const loginURL = request.nextUrl.clone();
  loginURL.pathname = "/login";
  loginURL.searchParams.set("redirect-to", pathname);

  // Allow access to /login
  if (!accessToken && authRoutes.includes(pathname)) return NextResponse.next();

  // Redirect unauthenticated users trying to access protected pages
  if (!accessToken) return NextResponse.redirect(loginURL);

  // Token exists, check expiration
  if (isTokenExpired(accessToken)) {
    return NextResponse.redirect(loginURL);
  }

  try {
    const decoded = jwtDecode(accessToken) as TAccessTokenData;
    const role = decoded?.role;

    // Redirect logged-in users away from /login
    if (authRoutes.includes(pathname)) {
      const redirectURL = request.nextUrl.clone();
      redirectURL.pathname = "/settings";
      return NextResponse.redirect(redirectURL);
    }

    // Block roles that should not access /settings and /settings/*
    if (
      isProtected &&
      !["superAdmin", "editor", "admin", "intern"].includes(role || "")
    ) {
      return NextResponse.redirect(new URL("/unauthorized", request.url));
    }

    return NextResponse.next();
  } catch (error) {
    console.error("Error decoding access token:", error);
    return NextResponse.redirect(loginURL);
  }
}

export const config = {
  matcher: [
    "/settings",
    "/settings/:path*",
    "/login",
    "/((?!api|_next/static|_next/image|favicon.ico|excluded-path-1|excluded-path-2).*)",
  ],
};

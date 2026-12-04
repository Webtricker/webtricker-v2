
import { DecodedToken, verifyToken } from "@/lib/auth";
import { jwtDecode } from "jwt-decode";
import { NextRequest } from "next/server";
export const isTokenExpired = (token: string): boolean => {
  try {
    const decoded = jwtDecode(token);
    const currentTime = Math.floor(Date.now() / 1000);

    if (!decoded.exp) return true;
    return decoded?.exp < currentTime;
  } catch (error) {
    console.error('Invalid token', error);
    return true; // Treat invalid tokens as expired
  }
}

export const getJwtExpiration = (token: string): number => {
  try {
    const decoded: { exp?: number } = jwtDecode(token);
    return decoded.exp ? decoded.exp * 1000 : 0;
  } catch (error) {
    console.error("Error decoding JWT:", error);
    return 0;
  }
};


/** True when the request carries a valid admin, superAdmin or editor token. Never throws. */
export const isAdminRequest = async (req: NextRequest): Promise<boolean> => {
  try {
    return await verifyAdmin(req);
  } catch {
    return false;
  }
};

/**
 * Headers for a response whose content depends on who is asking.
 * Admin responses (which may include drafts) must never be stored by a shared cache.
 */
export const authScopedHeaders = (admin: boolean): Record<string, string> =>
  admin ? { "Cache-Control": "private, no-store", Vary: "Cookie" } : { Vary: "Cookie" };

export const verifyAdmin = async (req: NextRequest): Promise<true> => {
  const token = req.cookies.get('accessToken')?.value;
  
  if (!token) {
    throw new Error('Access token missing');
  }

  const decoded = verifyToken(token) as DecodedToken | null;

  if (!decoded) {
    throw new Error('Invalid or expired token');
  }

  if (!["admin", "superAdmin", "editor"].includes(decoded.role || "")) {
    throw new Error('Forbidden: Admins only');
  }

  return true;
};



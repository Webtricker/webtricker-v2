import { NextRequest, NextResponse } from 'next/server';
import dbConnect from '@/lib/dbConnect';
import ChatSession from '@/models/ChatSession';
import { adminGuard } from '@/utils/validator';

export async function GET(req: NextRequest) {
  // Admin login is checked first, before the body is read or the database is touched.
  const denied = await adminGuard(req);
  if (denied) return denied;

  await dbConnect();

  // Fetch all escalated or resolved sessions (sorted by newest first)
  const sessions = await ChatSession.find({ status: { $in: ['ESCALATED', 'RESOLVED'] } })
    .sort({ updatedAt: -1 })
    .limit(200)
    .lean();

  return NextResponse.json({ sessions });
}

import connectToDatabase from "@/lib/dbConnect";
import ActivityLog from "@/models/ActivityLog";
import { adminGuard } from "@/utils/validator";
import { NextRequest, NextResponse } from "next/server";

export const GET = async (req: NextRequest) => {
    // Admin login is checked first, before the body is read or the database is touched.
    const denied = await adminGuard(req);
    if (denied) return denied;

    try {
        await connectToDatabase();

        const logs = await ActivityLog.find()
            .sort({ createdAt: -1 })
            .limit(50)
            .lean();

        return NextResponse.json(
            { success: true, logs },
            { status: 200 }
        );
    } catch (error: any) {
        console.error('Error fetching activity logs:', error);
        return NextResponse.json(
            { success: false, message: 'Internal Server Error' },
            { status: 500 }
        );
    }
};

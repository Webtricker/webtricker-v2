import connectToDatabase from "@/lib/dbConnect";
import TermsAndCondition from "@/models/TermAndConditionsPage";
import { adminGuard } from "@/utils/validator";

import { NextRequest, NextResponse } from "next/server";

export const PUT = async (req: NextRequest) => {
    // Admin login is checked first, before the body is read or the database is touched.
    const denied = await adminGuard(req);
    if (denied) return denied;

    try {
        await connectToDatabase();

        // Expect a single data object from the request body
        const { id, data } = await req.json();

        // Check if the data and its ID are present
        if (!id) {
            return NextResponse.json(
                { success: false, error: true, message: "Missing document ID" },
                { status: 400 }
            );
        }

        // Use the _id from the data object to find and update
        const termsAndCondition = await TermsAndCondition.findByIdAndUpdate(id, data);

        // If no document was found with that ID, handle the case
        if (!termsAndCondition) {
            return NextResponse.json(
                { success: false, error: true, message: "Document not found" },
                { status: 404 }
            );
        }

        return NextResponse.json(
            { success: true, message: "Data updated", data: termsAndCondition },
            { status: 200 }
        );
    } catch (error: any) {
        console.error(error);
        return NextResponse.json(
            { success: false, message: 'Internal Server Error' },
            { status: 500 }
        );
    }
};

export const GET = async () => {
    try {
        await connectToDatabase();

        const data = await TermsAndCondition.findOne().lean();

        return NextResponse.json(
            {
                success: true,
                data,
            },
            { status: 200 }
        );
    } catch (error) {
        console.error('Error fetching terms and condition page data.', error);
        return NextResponse.json(
            { success: false, message: 'Internal Server Error' },
            { status: 500 }
        );
    }
};
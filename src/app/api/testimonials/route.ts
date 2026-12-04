import connectToDatabase from "@/lib/dbConnect";
import Testimonial from "@/models/Testimonials";
import { adminGuard } from "@/utils/validator";

import { NextRequest, NextResponse } from "next/server";
export const POST = async (req: NextRequest) => {
    // Admin login is checked first, before the body is read or the database is touched.
    const denied = await adminGuard(req);
    if (denied) return denied;

    try {
        await connectToDatabase();

        const data = await req.json() || {};
        if (!data) {
            return NextResponse.json(
                { success: false, error: true, message: "Missing Testimonial data" },
                { status: 400 }
            );
        }

        const testimonialsData = await Testimonial.create(data);


        return NextResponse.json(
            { success: true, message: "Testimonial data added", testimonialsData },
            { status: 200 }
        );
    } catch (error: any) {
        console.error(error);
        if (error.code === 11000) {
            return NextResponse.json(
                { success: false, error: true, message: "Testimonial data exists in the database" },
                { status: 409 }
            );
        }
        return NextResponse.json(
            { success: false, message: 'Internal Server Error' },
            { status: 500 }
        );
    }
}
    ;

export const GET = async () => {
    try {
        await connectToDatabase();
        const testimonialsData = await Testimonial.find({});
        return NextResponse.json(
            {
                success: true,
                testimonialsData,
            },
            { status: 200 }
        );
    } catch (error) {
        console.error('Error fetching testimonial data.', error);
        return NextResponse.json(
            { success: false, message: 'Internal Server Error' },
            { status: 500 }
        );
    }
};
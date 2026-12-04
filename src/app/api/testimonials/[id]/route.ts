import { NextRequest, NextResponse } from "next/server";
import connectToDatabase from "@/lib/dbConnect";
import { adminGuard } from "@/utils/validator";
import Testimonial from "@/models/Testimonials";

export const GET = async (
    _: NextRequest,
    { params }: { params: Promise<{ id: string }> }
) => {
    const asyncParams = await params;
    const _id = asyncParams.id;
    try {
        await connectToDatabase();

        const testimonialData = await Testimonial.findOne({ _id });
        return NextResponse.json(
            { success: true, testimonialData },
            { status: 200 }
        );
    }
    catch (err) {
        console.error('Error fetching testimonial data:', err);
        return NextResponse.json(
            { error: true, message: 'Internal Server Error' },
            { status: 500 }
        );
    }

}

export const PUT = async (
    req: NextRequest,
    { params }: { params: Promise<{ id: string }> }
) => {
    // Admin login is checked first, before the body is read or the database is touched.
    const denied = await adminGuard(req);
    if (denied) return denied;

    const asyncParams = await params;
    const _id = asyncParams.id;

    try {
        await connectToDatabase();

        const body = await req.json();

        if (!body || Object.keys(body).length === 0) {
            return NextResponse.json(
                { success: false, message: "Request body is empty." },
                { status: 400 }
            );
        }

        const testimonialData = await Testimonial.findByIdAndUpdate(_id, { ...body }, { new: true });
        return NextResponse.json(
            { success: true, testimonialData },
            { status: 200 }
        );
    }
    catch (err: any) {
        console.error('Error during updating testimonial info:', err);

        if (err?.code === 11000) {
            return NextResponse.json(
                { success: false, error: true, message: "Duplicate entry in testimonial data." },
                { status: 409 }
            );
        }

        return NextResponse.json(
            { error: true, message: 'Internal Server Error' },
            { status: 500 }
        );
    }

}

export const DELETE = async (
    req: NextRequest,
    { params }: { params: Promise<{ id: string }> }
) => {
    // Admin login is checked first, before the body is read or the database is touched.
    const denied = await adminGuard(req);
    if (denied) return denied;

    const asyncParams = await params;
    const _id = asyncParams.id;

    try {
        await connectToDatabase();

        const result = await Testimonial.findByIdAndDelete(_id);
        return NextResponse.json(
            { success: true, result },
            { status: 200 }
        );
    }
    catch (err) {
        console.error('Error deleting testimonial info:', err);
        return NextResponse.json(
            { error: true, message: 'Internal Server Error' },
            { status: 500 }
        );
    }

}

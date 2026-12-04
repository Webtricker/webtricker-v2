import connectToDatabase from "@/lib/dbConnect";
import Posts from "@/models/Posts";
import { authScopedHeaders, isAdminRequest } from "@/utils/validator";
import mongoose from "mongoose";
import { NextRequest, NextResponse } from "next/server";

export const GET = async (req: NextRequest) => {
    try {
        await connectToDatabase();

        const { searchParams } = new URL(req.url);
        const postType = searchParams.get("postType") || "blog";
        const categoryId = searchParams.get("categoryId") || null;

        const admin = await isAdminRequest(req);
        // Drafts are only counted for a signed-in admin.
        const query: any = admin ? { postType } : { postType, published: true };
        
        if (categoryId && mongoose.Types.ObjectId.isValid(categoryId)) {
            query['category'] = new mongoose.Types.ObjectId(categoryId);
        } else if (categoryId) {
            return NextResponse.json(
                { success: false, message: 'Invalid categoryId' },
                { status: 400 }
            );
        }



        const counts = await Posts.countDocuments(query)

        return NextResponse.json(
            {
                success: true,
                counts,
            },
            { status: 200, headers: authScopedHeaders(admin) }
        );
    } catch (error) {
        console.error('Error counting posts from database.', error);
        return NextResponse.json(
            { success: false, message: 'Internal Server Error' },
            { status: 500 }
        );
    }
};
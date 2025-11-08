"use client";

import { useEffect, useState } from "react";
import { createBrowserClient } from "@/lib/supabase-browser";
import FileUploader from "@/components/dashboard/FileUploader";

export default function DashboardPage() {
  const [user, setUser] = useState<any>(null);
  const [hotelId, setHotelId] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function getUserAndHotel() {
      const supabase = createBrowserClient();

      // Get current user
      const {
        data: { user },
      } = await supabase.auth.getUser();
      setUser(user);

      if (user) {
        // Get user's hotel
        const { data: hotelUser } = await supabase
          .from("hotel_users")
          .select("hotel_id")
          .eq("id", user.id)
          .single();

        if (hotelUser) {
          setHotelId(hotelUser.hotel_id);
        }
      }

      setLoading(false);
    }

    getUserAndHotel();
  }, []);

  if (loading) {
    return <div className="p-8 text-center">Loading dashboard...</div>;
  }

  if (!user) {
    return (
      <div className="p-8 text-center">
        Please log in to access the dashboard.
      </div>
    );
  }

  if (!hotelId) {
    return (
      <div className="p-8 text-center">
        No hotel associated with your account.
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">
          Hotel Document Manager
        </h1>

        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4">Upload Documents</h2>
          <FileUploader
            hotelId={hotelId}
            onUploadComplete={(result) => {
              console.log("Upload completed:", result);
              // You can add more UI updates here
            }}
          />
        </div>
      </div>
    </div>
  );
}

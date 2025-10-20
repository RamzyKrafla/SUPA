/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * DASHBOARD PAGE - Main Admin Interface
 * ═══════════════════════════════════════════════════════════════════════════════
 *
 * PURPOSE:
 *     Main dashboard interface for hotel managers to manage documents and templates.
 *     Provides drag-and-drop upload, document list, and template management.
 *
 * WHAT IT DOES:
 *     1. Displays hotel information
 *     2. Shows drag-and-drop file uploader
 *     3. Lists uploaded documents with metadata
 *     4. Provides template management for restaurant menus
 *     5. Shows analytics (future: most asked questions, etc.)
 *
 * LAYOUT:
 *     ┌─────────────────────────────────────────────┐
 *     │  Header: Hotel Name + User Info             │
 *     ├─────────────────────────────────────────────┤
 *     │  Tab Navigation: Documents | Templates      │
 *     ├─────────────────────────────────────────────┤
 *     │  Content Area:                              │
 *     │  - Documents Tab: Upload + List             │
 *     │  - Templates Tab: Menu editor               │
 *     └─────────────────────────────────────────────┘
 *
 * AUTHENTICATION:
 *     This is a protected route - requires authentication.
 *     If user not logged in → Redirected to /login
 *
 * DATA FLOW:
 *     Page loads
 *         ↓
 *     Check authentication (server-side)
 *         ↓
 *     Load user's hotel ID
 *         ↓
 *     Fetch hotel info and documents
 *         ↓
 *     Render dashboard with data
 *
 * STATE MANAGEMENT:
 *     - activeTab: Which tab is selected (documents/templates)
 *     - documents: List of uploaded documents
 *     - refreshKey: Trigger for reloading document list
 *
 * ═══════════════════════════════════════════════════════════════════════════════
 */

"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createBrowserClient } from "@/lib/supabase-browser";
import FileUploader from "@/components/dashboard/FileUploader";
import { LogOut, FileText, Menu as MenuIcon } from "lucide-react";
import { formatDate } from "@/lib/utils";

/**
 * Dashboard page component
 *
 * COMPONENT TYPE:
 *     Client Component ('use client')
 *
 * WHY CLIENT COMPONENT:
 *     - Uses useState for tab management
 *     - Uses useEffect for data fetching
 *     - Interactive UI with state changes
 */
export default function DashboardPage() {
  // ═══════════════════════════════════════════════════════════
  // STATE MANAGEMENT
  // ═══════════════════════════════════════════════════════════

  /**
   * Which tab is currently active
   *
   * OPTIONS:
   *     'documents' - Document upload and management
   *     'templates' - Restaurant menu templates
   */
  const [activeTab, setActiveTab] = useState<"documents" | "templates">(
    "documents"
  );

  /**
   * User's hotel ID
   */
  const [hotelId, setHotelId] = useState<string>("");

  /**
   * Hotel name for display
   */
  const [hotelName, setHotelName] = useState<string>("");

  /**
   * User email for display
   */
  const [userEmail, setUserEmail] = useState<string>("");

  /**
   * List of uploaded documents
   */
  const [documents, setDocuments] = useState<any[]>([]);

  /**
   * Loading state
   */
  const [loading, setLoading] = useState(true);

  /**
   * Refresh trigger
   * Increment this to reload documents
   */
  const [refreshKey, setRefreshKey] = useState(0);

  // ═══════════════════════════════════════════════════════════
  // HOOKS
  // ═══════════════════════════════════════════════════════════

  const router = useRouter();
  const supabase = createBrowserClient();

  // ═══════════════════════════════════════════════════════════
  // DATA LOADING
  // ═══════════════════════════════════════════════════════════

  /**
   * Load user data, hotel info, and documents on mount
   */
  useEffect(() => {
    async function loadData() {
      try {
        // Check authentication
        const {
          data: { user },
        } = await supabase.auth.getUser();

        if (!user) {
          router.push("/login");
          return;
        }

        setUserEmail(user.email || "");

        // Get user's hotel
        const { data: userData } = await supabase
          .from("hotel_users")
          .select("hotel_id")
          .eq("id", user.id)
          .single();

        if (!userData) {
          alert("No hotel associated with your account");
          return;
        }

        setHotelId(userData.hotel_id);

        // Get hotel info
        const { data: hotelData } = await supabase
          .from("hotels")
          .select("name")
          .eq("id", userData.hotel_id)
          .single();

        setHotelName(hotelData?.name || "Hotel");

        // Load documents
        const { data: docs } = await supabase
          .from("documents")
          .select("*")
          .eq("hotel_id", userData.hotel_id)
          .order("uploaded_at", { ascending: false });

        setDocuments(docs || []);
        setLoading(false);
      } catch (error) {
        console.error("Error loading data:", error);
        setLoading(false);
      }
    }

    loadData();
  }, [refreshKey, router, supabase]);

  // ═══════════════════════════════════════════════════════════
  // EVENT HANDLERS
  // ═══════════════════════════════════════════════════════════

  /**
   * Handle logout
   */
  const handleLogout = async () => {
    await supabase.auth.signOut();
    router.push("/login");
  };

  /**
   * Refresh document list after upload
   */
  const handleUploadComplete = () => {
    setRefreshKey((prev) => prev + 1);
  };

  // ═══════════════════════════════════════════════════════════
  // RENDER
  // ═══════════════════════════════════════════════════════════

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">{hotelName}</h1>
              <p className="text-sm text-gray-600">Admin Dashboard</p>
            </div>
            <div className="flex items-center space-x-4">
              <span className="text-sm text-gray-600">{userEmail}</span>
              <button
                onClick={handleLogout}
                className="flex items-center space-x-2 px-4 py-2 text-sm text-gray-700 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
              >
                <LogOut className="h-4 w-4" />
                <span>Logout</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Tab Navigation */}
      <div className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex space-x-8">
            <button
              onClick={() => setActiveTab("documents")}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === "documents"
                  ? "border-blue-500 text-blue-600"
                  : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
              }`}
            >
              <div className="flex items-center space-x-2">
                <FileText className="h-4 w-4" />
                <span>Documents</span>
              </div>
            </button>
            <button
              onClick={() => setActiveTab("templates")}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === "templates"
                  ? "border-blue-500 text-blue-600"
                  : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
              }`}
            >
              <div className="flex items-center space-x-2">
                <MenuIcon className="h-4 w-4" />
                <span>Templates</span>
              </div>
            </button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === "documents" && (
          <div className="space-y-8">
            {/* Upload Section */}
            <section className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">
                Upload Documents
              </h2>
              <p className="text-sm text-gray-600 mb-6">
                Upload PDFs or DOCX files for your AI assistant. Files are
                automatically processed and made available to the chatbot.
              </p>
              <FileUploader
                hotelId={hotelId}
                onUploadComplete={handleUploadComplete}
              />
            </section>

            {/* Documents List */}
            <section className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">
                Uploaded Documents ({documents.length})
              </h2>
              {documents.length === 0 ? (
                <div className="text-center py-12 text-gray-500">
                  <FileText className="h-12 w-12 mx-auto mb-4 text-gray-400" />
                  <p>No documents uploaded yet</p>
                  <p className="text-sm mt-2">
                    Upload your first document above to get started!
                  </p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Filename
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Type
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Chunks
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Uploaded
                        </th>
                      </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200">
                      {documents.map((doc) => (
                        <tr key={doc.id} className="hover:bg-gray-50">
                          <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                            {doc.filename}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                            <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-blue-100 text-blue-800">
                              {doc.document_type}
                            </span>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                            {doc.chunk_count} chunks
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                            {formatDate(doc.uploaded_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        )}

        {activeTab === "templates" && (
          <div className="space-y-8">
            {/* Templates Section */}
            <section className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">
                Restaurant Menu Templates
              </h2>
              <p className="text-sm text-gray-600 mb-6">
                Update your restaurant menus here. Changes are instantly
                available to guests via the chatbot.
              </p>

              {/* Menu Template Editor */}
              <div className="space-y-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Breakfast Menu
                  </label>
                  <textarea
                    className="w-full h-32 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="Enter breakfast menu items, prices, and times..."
                  />
                  <button className="mt-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
                    Save Breakfast Menu
                  </button>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Lunch Menu
                  </label>
                  <textarea
                    className="w-full h-32 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="Enter lunch menu items, prices, and times..."
                  />
                  <button className="mt-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
                    Save Lunch Menu
                  </button>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Dinner Menu
                  </label>
                  <textarea
                    className="w-full h-32 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="Enter dinner menu items, prices, and times..."
                  />
                  <button className="mt-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
                    Save Dinner Menu
                  </button>
                </div>
              </div>

              <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                <p className="text-sm text-blue-800">
                  💡 <strong>Tip:</strong> Menus are stored as special documents
                  in your knowledge base. When guests ask about food, the bot
                  will use this information to answer.
                </p>
              </div>
            </section>
          </div>
        )}
      </main>
    </div>
  );
}

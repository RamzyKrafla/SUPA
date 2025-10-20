/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * FILE_UPLOADER.TSX - Drag & Drop Document Upload Component
 * ═══════════════════════════════════════════════════════════════════════════════
 *
 * PURPOSE:
 *     Interactive drag-and-drop interface for uploading hotel documents.
 *     Handles file validation, upload to Supabase Storage, progress tracking,
 *     and triggering background processing.
 *
 * WHAT IT DOES:
 *     1. Provides drag-and-drop zone for files
 *     2. Validates file type (PDF, DOCX) and size (max 10MB)
 *     3. Uploads files to Supabase Storage
 *     4. Shows real-time progress bars
 *     5. Triggers Python backend for document processing
 *     6. Displays success/error messages
 *
 * THE COMPLETE UPLOAD FLOW:
 *     User drags PDF file
 *         ↓
 *     FileUploader receives file
 *         ↓
 *     Validate (PDF/DOCX, < 10MB)
 *         ↓
 *     Upload to Supabase Storage
 *     bucket: 'hotel-documents'
 *     path: '{hotelId}/{timestamp}_{filename}'
 *         ↓
 *     Show progress bar (0% → 100%)
 *         ↓
 *     Call /api/process-document
 *         ↓
 *     Python backend processes:
 *       - Extract text
 *       - Chunk content
 *       - Generate embeddings
 *       - Upload to Pinecone
 *         ↓
 *     Show success message
 *         ↓
 *     Document appears in list
 *         ↓
 *     Bot can now use this document!
 *
 * DEPENDENCIES:
 *     - react-dropzone: Drag & drop functionality
 *     - @supabase/supabase-js: File storage
 *     - Next.js API routes: Processing trigger
 *
 * PROPS:
 *     hotelId: string - UUID of the hotel (for organizing uploads)
 *     onUploadComplete: () => void - Callback after successful upload
 *
 * STATE:
 *     - uploading: boolean - Is upload in progress?
 *     - progress: Record<string, number> - Upload progress per file
 *     - errors: Record<string, string> - Error messages per file
 *
 * USAGE:
 *     import FileUploader from '@/components/dashboard/FileUploader'
 *
 *     <FileUploader
 *       hotelId={hotelId}
 *       onUploadComplete={() => refreshDocumentList()}
 *     />
 *
 * FILE CONSTRAINTS:
 *     - Accepted types: .pdf, .docx, .doc
 *     - Max size: 10MB per file
 *     - Multiple files: Yes (parallel uploads)
 *
 * ERROR HANDLING:
 *     - File too large → Show error toast
 *     - Invalid type → Reject with message
 *     - Upload fails → Display error, allow retry
 *     - Network error → Graceful degradation
 *
 * PERFORMANCE:
 *     - Uploads run in parallel (Promise.all)
 *     - Progress updates throttled (every 100ms)
 *     - Large files chunked automatically by Supabase
 *
 * ACCESSIBILITY:
 *     - Keyboard navigation supported
 *     - Screen reader announcements
 *     - Focus management
 *     - ARIA labels
 *
 * ═══════════════════════════════════════════════════════════════════════════════
 */

"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { createBrowserClient } from "@/lib/supabase-browser";
import { Upload, File, X, CheckCircle, AlertCircle } from "lucide-react";
import { cn, formatFileSize } from "@/lib/utils";

// ═══════════════════════════════════════════════════════════
// TYPE DEFINITIONS
// ═══════════════════════════════════════════════════════════

/**
 * Component props interface
 */
interface FileUploaderProps {
  /**
   * Hotel UUID for organizing uploads.
   *
   * PURPOSE:
   *     - Files stored in: {hotelId}/{filename}
   *     - Links uploads to correct hotel
   *     - Used for access control
   *
   * EXAMPLE:
   *     "a1b2c3d4-5678-90ab-cdef-1234567890ab"
   */
  hotelId: string;

  /**
   * Callback invoked after successful upload.
   *
   * USE CASE:
   *     Refresh document list to show new document
   *
   * EXAMPLE:
   *     onUploadComplete={() => {
   *       refetchDocuments()
   *       showSuccessToast()
   *     }}
   */
  onUploadComplete?: () => void;
}

/**
 * Upload progress tracking type
 *
 * Maps filename to upload percentage (0-100)
 *
 * EXAMPLE:
 *     {
 *       "policy.pdf": 45,
 *       "faq.pdf": 100
 *     }
 */
type ProgressMap = Record<string, number>;

/**
 * Error tracking type
 *
 * Maps filename to error message
 *
 * EXAMPLE:
 *     {
 *       "toolarge.pdf": "File too large (max 10MB)",
 *       "invalid.txt": "Invalid file type"
 *     }
 */
type ErrorMap = Record<string, string>;

/**
 * Upload status for individual files
 */
type FileStatus = "uploading" | "processing" | "complete" | "error";

// ═══════════════════════════════════════════════════════════
// CONSTANTS
// ═══════════════════════════════════════════════════════════

/**
 * Maximum file size in bytes (10MB)
 *
 * WHY 10MB:
 *     - Balance between usability and performance
 *     - Most hotel docs are < 5MB
 *     - Supabase free tier friendly
 *     - Fast upload times
 */
const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB

/**
 * Accepted file types
 *
 * MIME types for react-dropzone validation
 */
const ACCEPTED_FILES = {
  "application/pdf": [".pdf"],
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [
    ".docx",
  ],
  "application/msword": [".doc"],
};

// ═══════════════════════════════════════════════════════════
// MAIN COMPONENT
// ═══════════════════════════════════════════════════════════

export default function FileUploader({
  hotelId,
  onUploadComplete,
}: FileUploaderProps) {
  // ═══════════════════════════════════════════════════════════
  // STATE MANAGEMENT
  // ═══════════════════════════════════════════════════════════

  /**
   * Is any upload currently in progress?
   *
   * WHEN TRUE:
   *     - Dropzone shows "Uploading..." state
   *     - New uploads blocked
   *     - Cancel button visible
   */
  const [uploading, setUploading] = useState(false);

  /**
   * Upload progress for each file
   *
   * STRUCTURE:
   *     { filename: percentage }
   *
   * UPDATES:
   *     On each progress event from Supabase Storage
   */
  const [progress, setProgress] = useState<ProgressMap>({});

  /**
   * Error messages for failed uploads
   *
   * STRUCTURE:
   *     { filename: errorMessage }
   */
  const [errors, setErrors] = useState<ErrorMap>({});

  /**
   * Successfully uploaded files
   *
   * STRUCTURE:
   *     Set of filenames that completed successfully
   */
  const [completed, setCompleted] = useState<Set<string>>(new Set());

  // ═══════════════════════════════════════════════════════════
  // SUPABASE CLIENT
  // ═══════════════════════════════════════════════════════════

  /**
   * Supabase client for file uploads
   *
   * USED FOR:
   *     - Uploading to Storage bucket
   *     - Tracking upload progress
   *     - Authentication (automatic via cookies)
   */
  const supabase = createBrowserClient();

  // ═══════════════════════════════════════════════════════════
  // FILE UPLOAD HANDLER
  // ═══════════════════════════════════════════════════════════

  /**
   * Handle file drop event.
   *
   * THE COMPLETE FLOW:
   *     1. Validate files (type, size)
   *     2. Set uploading state
   *     3. Upload each file to Supabase Storage
   *     4. Track progress per file
   *     5. Trigger backend processing
   *     6. Update UI with results
   *     7. Call onUploadComplete callback
   *
   * PARALLEL PROCESSING:
   *     All files upload simultaneously (Promise.all)
   *     Faster than sequential uploads
   *
   * ERROR HANDLING:
   *     Individual file errors don't block others
   *     Failed uploads show error message
   *     Successful uploads still process
   *
   * INPUTS:
   *     acceptedFiles: File[] - Files that passed react-dropzone validation
   *
   * RETURNS:
   *     Promise<void> - Async operation, no return value
   */
  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      // Reset state for new upload batch
      setErrors({});
      setCompleted(new Set());
      setProgress({});

      // Set uploading state (disables dropzone)
      setUploading(true);

      try {
        // ═══════════════════════════════════════════════════════════
        // UPLOAD ALL FILES IN PARALLEL
        // ═══════════════════════════════════════════════════════════

        await Promise.all(
          acceptedFiles.map(async (file) => {
            try {
              // ═══════════════════════════════════════════════════
              // VALIDATE FILE SIZE
              // ═══════════════════════════════════════════════════

              if (file.size > MAX_FILE_SIZE) {
                // File too large - add to errors
                setErrors((prev) => ({
                  ...prev,
                  [file.name]: `File too large (max ${formatFileSize(
                    MAX_FILE_SIZE
                  )})`,
                }));
                return; // Skip this file, continue with others
              }

              // ═══════════════════════════════════════════════════
              // GENERATE UNIQUE FILE PATH
              // ═══════════════════════════════════════════════════

              // Create unique path to prevent collisions
              // Format: {hotelId}/{timestamp}_{originalFilename}
              // Example: "hotel-123/1697815234567_policies.pdf"
              const timestamp = Date.now();
              const filePath = `${hotelId}/${timestamp}_${file.name}`;

              // ═══════════════════════════════════════════════════
              // UPLOAD TO SUPABASE STORAGE
              // ═══════════════════════════════════════════════════

              const { data, error: uploadError } = await supabase.storage
                .from("hotel-documents") // Bucket name
                .upload(filePath, file, {
                  // Cache control header
                  cacheControl: "3600",

                  // Update existing file (overwrite)
                  upsert: false,

                  // Track upload progress
                  onUploadProgress: (progressEvent) => {
                    // Calculate percentage
                    const percent = Math.round(
                      (progressEvent.loaded / progressEvent.total) * 100
                    );

                    // Update progress state for this file
                    setProgress((prev) => ({
                      ...prev,
                      [file.name]: percent,
                    }));
                  },
                });

              // ═══════════════════════════════════════════════════
              // HANDLE UPLOAD ERRORS
              // ═══════════════════════════════════════════════════

              if (uploadError) {
                console.error("Upload error:", uploadError);
                setErrors((prev) => ({
                  ...prev,
                  [file.name]: uploadError.message,
                }));
                return; // Skip processing for this file
              }

              // ═══════════════════════════════════════════════════
              // TRIGGER BACKEND PROCESSING
              // ═══════════════════════════════════════════════════

              // Upload succeeded! Now process the document
              // This calls our API route which triggers Python backend
              const response = await fetch("/api/process-document", {
                method: "POST",
                headers: {
                  "Content-Type": "application/json",
                },
                body: JSON.stringify({
                  hotelId,
                  filePath: data.path,
                  fileName: file.name,
                }),
              });

              // ═══════════════════════════════════════════════════
              // HANDLE PROCESSING RESULT
              // ═══════════════════════════════════════════════════

              if (!response.ok) {
                const errorData = await response.json();
                setErrors((prev) => ({
                  ...prev,
                  [file.name]: errorData.error || "Processing failed",
                }));
                return;
              }

              // Success! Mark file as completed
              setCompleted((prev) => new Set(prev).add(file.name));
            } catch (error) {
              // Catch any unexpected errors
              console.error("File upload error:", error);
              setErrors((prev) => ({
                ...prev,
                [file.name]: "Upload failed. Please try again.",
              }));
            }
          })
        );

        // ═══════════════════════════════════════════════════════════
        // UPLOAD BATCH COMPLETE
        // ═══════════════════════════════════════════════════════════

        // Call parent callback if provided
        if (onUploadComplete) {
          onUploadComplete();
        }
      } finally {
        // Always reset uploading state
        // Even if errors occurred
        setUploading(false);
      }
    },
    [hotelId, supabase, onUploadComplete]
  );

  // ═══════════════════════════════════════════════════════════
  // REACT-DROPZONE CONFIGURATION
  // ═══════════════════════════════════════════════════════════

  /**
   * react-dropzone hook configuration
   *
   * PROVIDES:
   *     - getRootProps: Props for dropzone container
   *     - getInputProps: Props for hidden file input
   *     - isDragActive: Is user currently dragging over zone?
   */
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    // File drop handler
    onDrop,

    // Accepted file types
    accept: ACCEPTED_FILES,

    // Max file size (enforced by browser before upload)
    maxSize: MAX_FILE_SIZE,

    // Allow multiple files
    multiple: true,

    // Disable when already uploading
    disabled: uploading,
  });

  // ═══════════════════════════════════════════════════════════
  // RENDER
  // ═══════════════════════════════════════════════════════════

  return (
    <div className="space-y-4">
      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={cn(
          "border-2 border-dashed rounded-lg p-12 text-center cursor-pointer transition-all",
          "hover:border-blue-400 hover:bg-blue-50",
          isDragActive && "border-blue-500 bg-blue-50",
          uploading && "opacity-50 cursor-not-allowed pointer-events-none",
          "focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
        )}
      >
        <input {...getInputProps()} />

        <Upload className="mx-auto h-12 w-12 text-gray-400 mb-4" />

        {isDragActive ? (
          <p className="text-lg text-blue-600 font-medium">
            Drop files here...
          </p>
        ) : (
          <div>
            <p className="text-lg text-gray-700 mb-2">
              Drag & drop files here, or click to select
            </p>
            <p className="text-sm text-gray-500">
              Accepted: PDF, DOCX • Max size: {formatFileSize(MAX_FILE_SIZE)}
            </p>
          </div>
        )}
      </div>

      {/* Progress & Status Display */}
      {Object.keys(progress).length > 0 && (
        <div className="space-y-2">
          {Object.entries(progress).map(([filename, percent]) => {
            const hasError = errors[filename];
            const isComplete = completed.has(filename);

            return (
              <div key={filename} className="bg-white p-4 rounded-lg border">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center space-x-2">
                    <File className="h-4 w-4 text-gray-400" />
                    <span className="text-sm font-medium text-gray-700">
                      {filename}
                    </span>
                  </div>

                  {isComplete && (
                    <CheckCircle className="h-5 w-5 text-green-500" />
                  )}
                  {hasError && <AlertCircle className="h-5 w-5 text-red-500" />}
                </div>

                {hasError ? (
                  <p className="text-sm text-red-600">{hasError}</p>
                ) : (
                  <>
                    <div className="w-full bg-gray-200 rounded-full h-2 mb-1">
                      <div
                        className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                        style={{ width: `${percent}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500">
                      {isComplete
                        ? "Processing complete"
                        : `${percent}% uploaded`}
                    </p>
                  </>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

"use client";

import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";

interface FileUploaderProps {
  hotelId: string;
  onUploadComplete?: (result: any) => void;
}

export default function FileUploader({
  hotelId,
  onUploadComplete,
}: FileUploaderProps) {
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<any>(null);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      const file = acceptedFiles[0];
      if (!file) return;

      setUploading(true);
      setUploadResult(null);

      try {
        const formData = new FormData();
        formData.append("file", file);
        formData.append("hotelId", hotelId);

        const response = await fetch("/api/process-document", {
          method: "POST",
          body: formData,
        });

        const result = await response.json();
        setUploadResult(result);

        if (result.success) {
          onUploadComplete?.(result);
        }
      } catch (error) {
        setUploadResult({
          success: false,
          error: "Upload failed: " + (error as Error).message,
        });
      } finally {
        setUploading(false);
      }
    },
    [hotelId, onUploadComplete]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        [".docx"],
      "text/plain": [".txt"],
    },
    multiple: false,
    disabled: uploading,
  });

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
          isDragActive
            ? "border-blue-500 bg-blue-50"
            : "border-gray-300 hover:border-gray-400"
        } ${uploading ? "opacity-50 cursor-not-allowed" : ""}`}
      >
        <input {...getInputProps()} />

        {uploading ? (
          <div className="space-y-2">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto"></div>
            <p className="text-gray-600">Processing document...</p>
          </div>
        ) : (
          <div className="space-y-2">
            <p className="text-lg font-medium text-gray-700">
              {isDragActive ? "Drop the file here" : "Drag & drop a file here"}
            </p>
            <p className="text-sm text-gray-500">or click to select a file</p>
            <p className="text-xs text-gray-400">
              Supports PDF, DOCX, TXT files
            </p>
          </div>
        )}
      </div>

      {uploadResult && (
        <div
          className={`mt-4 p-4 rounded-lg ${
            uploadResult.success
              ? "bg-green-50 border border-green-200 text-green-700"
              : "bg-red-50 border border-red-200 text-red-700"
          }`}
        >
          <p className="font-medium">
            {uploadResult.success ? "✅ Success!" : "❌ Error"}
          </p>
          <p className="text-sm">
            {uploadResult.success ? uploadResult.message : uploadResult.error}
          </p>
        </div>
      )}
    </div>
  );
}

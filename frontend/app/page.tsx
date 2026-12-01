"use client";

import { useRef, useState } from "react";

export default function Home() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  function handleFile(selected: File | undefined) {
    if (!selected) return;
    if (selected.type !== "application/pdf") {
      setFile(null);
      setError("Please choose a PDF file.");
      return;
    }
    setError("");
    setFile(selected);
  }

  function handleDrop(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files[0]);
  }

  function handleUpload() {
    if (!file) return;
    // TODO: send the file to the backend API
    console.log("Uploading:", file.name);
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 bg-gray-50 p-6">
      <h1 className="text-3xl font-bold text-gray-900">Upload Your CV</h1>

      <div
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`flex h-64 w-full max-w-xl cursor-pointer items-center justify-center rounded-xl border-2 border-dashed text-center text-gray-600 ${
          dragging ? "border-blue-600 bg-blue-50" : "border-gray-300 bg-gray-100"
        }`}
      >
        {file ? file.name : "Drag and drop your PDF here"}
      </div>

      <input
        ref={inputRef}
        type="file"
        accept="application/pdf"
        className="hidden"
        onChange={(e) => handleFile(e.target.files?.[0])}
      />

      {error && <p className="text-red-600">{error}</p>}

      <button
        onClick={handleUpload}
        disabled={!file}
        className="rounded-lg bg-[#2563EB] px-8 py-2 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
      >
        Upload
      </button>
    </main>
  );
}
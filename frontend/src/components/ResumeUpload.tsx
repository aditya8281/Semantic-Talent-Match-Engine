"use client";

import { useState, useRef, type DragEvent, type ChangeEvent } from "react";

interface ResumeUploadProps {
  onFiles: (files: File[]) => void;
  files: File[];
  disabled: boolean;
}

export default function ResumeUpload({ onFiles, files, disabled }: ResumeUploadProps) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrag = (e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDragEnter = (e: DragEvent) => {
    e.preventDefault();
    if (!disabled) setDragging(true);
  };

  const handleDragLeave = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
  };

  const MAX_SIZE = 10 * 1024 * 1024; // 10 MB
  const [sizeWarning, setSizeWarning] = useState("");

  const filterValidFiles = (incoming: File[]): File[] => {
    const oversized = incoming.filter((f) => f.size > MAX_SIZE);
    if (oversized.length > 0) {
      setSizeWarning(`${oversized.length} file${oversized.length > 1 ? "s" : ""} over 10 MB limit`);
    } else {
      setSizeWarning("");
    }
    return incoming.filter((f) => f.size <= MAX_SIZE);
  };

  const handleDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    if (disabled) return;
    const incoming = Array.from(e.dataTransfer.files).filter(
      (f) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"),
    );
    const valid = filterValidFiles(incoming);
    if (valid.length > 0) onFiles(valid);
  };

  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    const incoming = Array.from(e.target.files || []).filter(
      (f) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"),
    );
    const valid = filterValidFiles(incoming);
    if (valid.length > 0) onFiles(valid);
  };

  const handleClick = () => inputRef.current?.click();

  const totalSize = files.reduce((acc, f) => acc + f.size, 0);
  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const removeFile = (idx: number) => {
    const next = files.filter((_, i) => i !== idx);
    onFiles(next);
  };

  const clearAll = () => onFiles([]);

  return (
    <div>
      <label className="block text-sm font-medium text-ink-200 mb-1">
        Resumes (PDF)
      </label>
      <div
        role="button"
        tabIndex={0}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") handleClick(); }}
        onClick={handleClick}
        onDragOver={handleDrag}
        onDragEnter={handleDragEnter}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        aria-label="Upload PDF resumes"
        className={`
          relative min-h-[100px] flex flex-col items-center justify-center rounded-lg border-2 border-dashed
          transition-colors cursor-pointer p-4
          ${disabled ? "bg-ink-800 border-ink-600 cursor-not-allowed" : ""}
          ${dragging ? "border-silk-500 bg-silk-500/10" : ""}
          ${!dragging && !disabled && files.length === 0 ? "border-ink-600 hover:border-ink-400 bg-ink-800" : ""}
          ${files.length > 0 && !dragging ? "border-emerald-600/50 bg-emerald-900/10" : ""}
        `}
      >
        {files.length > 0 ? (
          <div className="w-full text-center">
            <p className="text-sm font-medium text-ink-50">
              {files.length} file{files.length !== 1 ? "s" : ""} selected
            </p>
            <p className="text-xs text-ink-300 mt-0.5">
              {formatSize(totalSize)} total
            </p>
            <ul className="mt-2 space-y-0.5 max-h-24 overflow-y-auto">
              {files.map((f, i) => (
                <li key={i} className="flex items-center justify-between gap-2 text-xs text-ink-200 px-2">
                  <span className="truncate text-left">{f.name}</span>
                  <button
                    type="button"
                    onClick={(e) => { e.stopPropagation(); removeFile(i); }}
                    className="text-red-400 hover:text-red-300 flex-shrink-0 font-medium"
                    aria-label={`Remove ${f.name}`}
                  >
                    &times;
                  </button>
                </li>
              ))}
            </ul>
            <div className="mt-2 flex gap-2 justify-center">
              <button
                type="button"
                onClick={(e) => { e.stopPropagation(); handleClick(); }}
                className="text-xs text-silk-400 hover:text-silk-300 font-medium"
              >
                Add more
              </button>
              <button
                type="button"
                onClick={(e) => { e.stopPropagation(); clearAll(); }}
                className="text-xs text-red-400 hover:text-red-300 font-medium"
              >
                Clear all
              </button>
            </div>
          </div>
        ) : (
          <>
            <svg
              className="w-8 h-8 text-ink-400 mb-1"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
              />
            </svg>
            <p className="text-sm text-ink-300">
              <span className="text-silk-400 font-medium">Click to browse</span>{" "}
              or drag PDFs here
            </p>
            <p className="text-xs text-ink-400 mt-0.5">
              Select multiple files or drop a folder &mdash; PDF only, max 10 MB each
            </p>
          </>
        )}
      </div>

      {sizeWarning && (
        <p className="mt-2 text-xs text-red-400" role="alert">{sizeWarning}</p>
      )}

      <input
        ref={inputRef}
        type="file"
        multiple
        accept=".pdf"
        onChange={handleChange}
        className="hidden"
        disabled={disabled}
        aria-hidden="true"
      />
    </div>
  );
}

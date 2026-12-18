"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "@/services/api";
import { queryKeys } from "@/hooks/queryKeys";
import { useImportProgress } from "@/hooks/useSSE";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { ImportProgress } from "@/components/import/ImportProgress";
import { toast } from "sonner";
import type { ArchiveImportProgress } from "@/types";

const MAX_FILE_SIZE_BYTES = 500 * 1024 * 1024;

function validateZipFile(file: File | null): string | null {
  if (!file) return "Please choose an archive file.";
  const fileName = file.name.toLowerCase();
  const isZipType =
    fileName.endsWith(".zip") ||
    file.type.includes("zip") ||
    file.type === "application/x-zip-compressed";

  if (!isZipType) return "Only .zip files are supported.";
  if (file.size > MAX_FILE_SIZE_BYTES) {
    return "File is too large. Maximum supported size is 500MB.";
  }

  return null;
}

function mapImportError(error: unknown): string {
  const base = error instanceof Error ? error.message : "Import failed";
  const normalized = base.toLowerCase();

  if (normalized.includes("zip") && (normalized.includes("corrupt") || normalized.includes("invalid"))) {
    return "The ZIP appears corrupted or invalid. Export the archive again and retry.";
  }
  if (normalized.includes("413") || normalized.includes("too large")) {
    return "Upload failed because the archive is larger than the allowed limit.";
  }
  if (normalized.includes("network")) {
    return "Network error while uploading. Check connection and retry.";
  }

  return base;
}

interface ImportDialogProps {
  triggerLabel?: string;
}

export function ImportDialog({ triggerLabel = "Import Archive" }: ImportDialogProps) {
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadPercent, setUploadPercent] = useState(0);
  const [upload, setUpload] = useState<ArchiveImportProgress | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const progress = useImportProgress(upload);
  const handledUpload = useRef<ArchiveImportProgress | null>(null);
  const queryClient = useQueryClient();

  const fileValidationError = useMemo(() => validateZipFile(file), [file]);

  useEffect(() => {
    if (!upload || !progress || handledUpload.current === upload) return;
    if (progress.status !== "complete" && progress.status !== "error") return;
    handledUpload.current = upload;

    if (progress.status === "complete") {
      toast.success(progress.message || "Import complete");
      if (progress.delta && !progress.delta.no_changes) {
        for (const queryKey of [queryKeys.conversations.all, queryKeys.search.all,
          queryKeys.dateBrowse.all, queryKeys.favorites.all]) {
          void queryClient.invalidateQueries({ queryKey });
        }
      }
    } else {
      toast.error(progress.message || "Import failed");
    }
  }, [progress, queryClient, upload]);

  const isProcessing = progress?.status === "pending" || progress?.status === "processing";

  const resetDialogState = () => {
    setFile(null);
    setUploadPercent(0);
    if (!isProcessing) setUpload(null);
    setUploadError(null);
  };

  const runImport = async () => {
    const validationError = validateZipFile(file);
    if (!file || validationError) {
      setUploadError(validationError || "Please choose an archive file.");
      return;
    }

    setUploadError(null);
    setUpload(null);
    setUploading(true);
    setUploadPercent(0);
    try {
      const accepted = await api.uploadArchiveWithProgress(file, setUploadPercent);
      setUploadPercent(100);
      setUpload(accepted);
      toast.success("Import started");
    } catch (error) {
      setUploadError(mapImportError(error));
    } finally {
      setUploading(false);
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={(nextOpen) => {
        setOpen(nextOpen);
        if (!nextOpen) {
          resetDialogState();
        }
      }}
    >
      <DialogTrigger asChild>
        <Button>{triggerLabel}</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Import ChatGPT Archive</DialogTitle>
          <DialogDescription>
            Upload your ChatGPT export ZIP file. Maximum file size is 500MB.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-2">
          <Input
            type="file"
            accept=".zip,application/zip,application/x-zip-compressed"
            disabled={uploading || isProcessing}
            onChange={(event) => {
              setUploadError(null);
              setUploadPercent(0);
              setUpload(null);
              setFile(event.target.files?.[0] || null);
            }}
          />
          {fileValidationError && file ? (
            <p className="text-sm text-destructive">{fileValidationError}</p>
          ) : (
            <p className="text-sm text-muted-foreground">
              Accepted file type: `.zip`, max 500MB.
            </p>
          )}
        </div>

        <ImportProgress
          progress={progress}
          fileName={file?.name}
          uploadPercent={uploadPercent}
          uploadError={uploadError}
          onRetry={runImport}
        />

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => {
              resetDialogState();
            }}
            disabled={uploading || isProcessing}
          >
            Reset
          </Button>
          <Button
            onClick={runImport}
            disabled={Boolean(fileValidationError) || !file || uploading || isProcessing}
          >
            {uploading ? "Uploading..." : isProcessing ? "Importing..." : "Start Import"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

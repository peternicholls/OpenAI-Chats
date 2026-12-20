"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { ArchiveImportProgress } from "@/types";

interface ImportProgressProps {
  progress: ArchiveImportProgress | null;
  fileName?: string | null;
  uploadPercent?: number;
  uploadError?: string | null;
  onRetry?: () => void;
}

function formatPercent(value: number): string {
  return `${Math.max(0, Math.min(100, value)).toFixed(1)}%`;
}

export function ImportProgress({
  progress,
  fileName,
  uploadPercent,
  uploadError,
  onRetry,
}: ImportProgressProps) {
  const hasUploadProgress =
    typeof uploadPercent === "number" && uploadPercent > 0 && uploadPercent < 100;
  const hasError = Boolean(uploadError) || progress?.status === "error";
  const hasProcessingProgress = !hasError && progress && progress.status !== "idle";
  const delta = progress?.status === "complete" ? progress.delta : undefined;
  const message = uploadError || progress?.message;
  const fidelity = progress?.status === "complete" ? progress.fidelity : null;

  if (!hasUploadProgress && !hasProcessingProgress && !hasError) {
    return null;
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Import Progress</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {fileName ? (
          <div className="text-sm text-muted-foreground">
            File: <span className="font-medium text-foreground">{fileName}</span>
          </div>
        ) : null}

        {hasUploadProgress ? (
          <div className="space-y-2">
            <div className="text-sm text-muted-foreground">Uploading archive</div>
            <div className="h-2 w-full rounded bg-muted overflow-hidden">
              <div
                className="h-full bg-primary transition-all"
                style={{ width: `${Math.max(0, Math.min(100, uploadPercent))}%` }}
              />
            </div>
            <div className="text-sm">{formatPercent(uploadPercent || 0)}</div>
          </div>
        ) : null}

        {hasProcessingProgress ? (
          <div className="space-y-2">
            <div className="text-sm text-muted-foreground">
              {delta?.no_changes ? "No changes to the archive." : message || "Preparing import..."}
            </div>
            <div className="h-2 w-full rounded bg-muted overflow-hidden">
              <div
                className="h-full bg-primary transition-all"
                style={{ width: `${Math.max(0, Math.min(100, progress.percent))}%` }}
              />
            </div>
            <div className="text-sm">
              {progress.phase === "members" ? "Export members " : ""}{progress.current} / {progress.total} ({formatPercent(progress.percent)})
            </div>
          </div>
        ) : null}

        {delta ? (
          <dl className="grid grid-cols-2 gap-x-4 text-sm">
            <dt>Conversations added</dt><dd>{delta.conversations_added}</dd>
            <dt>Conversations updated</dt><dd>{delta.conversations_updated}</dd>
            <dt>Conversations unchanged</dt><dd>{delta.conversations_unchanged}</dd>
            <dt>Messages added</dt><dd>{delta.messages_added}</dd>
          </dl>
        ) : null}

        {fidelity && (
          <dl className="grid grid-cols-2 gap-x-4 text-sm">
            <dt>Export members</dt><dd>{fidelity.members}</dd>
            <dt>New source revisions</dt><dd>{fidelity.revisions_added}</dd>
            <dt>Conflicting source revisions</dt><dd>{fidelity.conflicting_revisions}</dd>
            <dt>Quarantined members</dt><dd>{fidelity.quarantined}</dd>
            <dt>Unsupported members preserved</dt><dd>{fidelity.unsupported}</dd>
            <dt>Indexed auxiliary records</dt><dd>{fidelity.auxiliary_records ?? 0}</dd>
          </dl>
        )}

        {hasError ? (
          <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3 space-y-3">
            <p className="text-sm text-destructive">
              {message || "Import failed. Please try again."}
            </p>
            {onRetry ? (
              <Button variant="outline" size="sm" onClick={onRetry}>
                Retry Import
              </Button>
            ) : null}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}

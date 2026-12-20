"use client";

import { useState, useEffect, useRef } from "react";
import { api } from "@/services/api";
import type { ArchiveImportProgress, ImportProgress } from "@/types";

export function useSSE(url?: string) {
    const [progress, setProgress] = useState<ImportProgress | null>(null);
    const [error, setError] = useState<string | null>(null);
    const eventSourceRef = useRef<EventSource | null>(null);
    const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

    function openConnection() {
        if (!url) return;

        if (reconnectTimerRef.current) {
            clearTimeout(reconnectTimerRef.current);
            reconnectTimerRef.current = null;
        }

        const eventSource = new EventSource(url);
        eventSourceRef.current = eventSource;
        setError(null);

        eventSource.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                setProgress(data);
                if (data.status === "complete" || data.status === "error") {
                    eventSource.close();
                }
            } catch {
                setError("Failed to parse progress data");
            }
        };

        eventSource.onerror = () => {
            setError("Connection lost, retrying...");
            eventSource.close();
            eventSourceRef.current = null;
            // Auto-reconnect after 3 seconds
            reconnectTimerRef.current = setTimeout(() => {
                openConnection();
            }, 3000);
        };
    }

    const connect = () => {
        openConnection();
    };

    const disconnect = () => {
        eventSourceRef.current?.close();
        eventSourceRef.current = null;
        if (reconnectTimerRef.current) {
            clearTimeout(reconnectTimerRef.current);
            reconnectTimerRef.current = null;
        }
    };

    useEffect(() => {
        return () => {
            eventSourceRef.current?.close();
            eventSourceRef.current = null;
            if (reconnectTimerRef.current) {
                clearTimeout(reconnectTimerRef.current);
                reconnectTimerRef.current = null;
            }
        };
    }, []);

    return { progress, error, connect, disconnect };
}

export function useImportProgress(upload: ArchiveImportProgress | null) {
    const [sample, setSample] = useState<{
        upload: ArchiveImportProgress;
        progress: ArchiveImportProgress;
    } | null>(null);

    useEffect(() => {
        if (!upload) return;
        let active = true;
        let timeout: ReturnType<typeof setTimeout> | undefined;

        const poll = async () => {
            try {
                const progress = await api.getImportProgress();
                if (!active) return;
                setSample({ upload, progress });
                if (["complete", "error", "idle", "cancelled"].includes(progress.status)) return;
            } catch {
                if (!active) return;
                setSample({ upload, progress: { ...upload, message: "Cannot check import progress. Retrying..." } });
            }
            timeout = setTimeout(poll, 2000);
        };
        void poll();

        return () => {
            active = false;
            clearTimeout(timeout);
        };
    }, [upload]);

    return sample?.upload === upload ? sample.progress : upload;
}

function savedLocations(source: string): string[] {
    if (source.length > 32768) return [];
    const match = source.match(/^<MapWidgetV3 [^<>]*? points=\{(\[.*\])\}(?: carousel=\{.*\})?\s*\/>$/);
    if (!match) return [];
    try {
        const points = JSON.parse(match[1]);
        if (
            !Array.isArray(points) ||
            points.length > 100 ||
            !points.every((point) => typeof point?.name === "string" && typeof point?.address === "string")
        )
            return [];
        return points.map((point) => `${point.name} — ${point.address}`);
    } catch {
        return [];
    }
}

const BROKEN_LABELS = new Set(["Malformed content", "Malformed attachment payload"]);

export function FallbackBlock({ label, text }: { label: string; text: string }) {
    const isBroken = BROKEN_LABELS.has(label);

    const containerClass = isBroken
        ? "rounded-lg border border-amber-200 bg-amber-50/80 p-4 text-sm text-amber-950 dark:border-amber-950/50 dark:bg-amber-950/20 dark:text-amber-100"
        : "rounded-lg border border-border bg-muted/40 p-4 text-sm text-foreground dark:bg-muted/20";

    const labelClass = isBroken
        ? "mb-2 text-xs font-semibold uppercase tracking-[0.16em] text-amber-800/80 dark:text-amber-200/80"
        : "mb-2 text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground";

    if (label.startsWith("Unsupported ") || label === "Diagram unavailable") {
        const locations = label === "Unsupported interactive map" ? savedLocations(text) : [];
        return (
            <>
                {locations.length > 0 && (
                    <ul className="list-disc pl-5">
                        {locations.map((location, i) => (
                            <li key={i}>{location}</li>
                        ))}
                    </ul>
                )}
                <details className={containerClass} data-testid="fallback-block">
                    <summary className="cursor-pointer focus-visible:outline-2">{label}</summary>
                    <pre className="mt-2 overflow-x-auto whitespace-pre-wrap wrap-break-word font-mono text-xs leading-6">
                        {text}
                    </pre>
                </details>
            </>
        );
    }

    return (
        <div className={containerClass} data-testid="fallback-block">
            <div className={labelClass}>{label}</div>
            <pre className="overflow-x-auto whitespace-pre-wrap wrap-break-word font-mono text-xs leading-6">
                {text}
            </pre>
        </div>
    );
}

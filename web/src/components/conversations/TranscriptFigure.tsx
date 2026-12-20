import { FigureTools, saveImage } from "./FigureTools";
import { DropdownMenuItem } from "@/components/ui/dropdown-menu";
import { fitDiagramLabels } from "../../charts/fitDiagramLabels";
import { useState, useMemo } from "react";
import type { FigureSegment } from "@/types";
import { useTheme } from "next-themes";

export function TranscriptFigure({ figure, width }: { figure: FigureSegment; width?: string | null }) {
    const { resolvedTheme } = useTheme();
    const [showSource, setShowSource] = useState(false);
    const [original, setOriginal] = useState(false);
    const spaced = resolvedTheme === "dark" ? figure.dark_spaced_url : figure.spaced_url;
    const saved = resolvedTheme === "dark" && figure.dark_image_url ? figure.dark_image_url : figure.image_url;
    const fitted = useMemo(() => fitDiagramLabels(spaced ?? saved), [spaced, saved]);
    const src = original ? saved : fitted;
    const adjusted = fitted !== saved;
    return (
        <figure
            className="group/plot @container relative my-0 min-w-0 w-full max-w-full self-stretch"
            style={{ width: width ?? undefined }}
        >
            <FigureTools
                title={figure.description}
                download={() => saveImage(src, "diagram.svg")}
                expanded={
                    <div className="overflow-auto">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                            alt={figure.description}
                            src={src}
                            className="mx-auto block max-h-[78dvh] w-full min-w-[560px] object-contain"
                        />
                    </div>
                }
                extra={
                    <>
                        {adjusted && (
                            <DropdownMenuItem onSelect={() => setOriginal(!original)}>
                                {original ? "Improve spacing" : "Original geometry"}
                            </DropdownMenuItem>
                        )}
                        {figure.source && (
                            <DropdownMenuItem onSelect={() => setShowSource(!showSource)}>
                                {showSource ? "Hide SVG source" : "View SVG source"}
                            </DropdownMenuItem>
                        )}
                    </>
                }
            />
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
                src={src}
                alt={figure.description}
                className={`mx-auto block h-auto w-full object-contain ${spaced ? "max-w-[560px]" : ""}`}
            />
            {showSource && (
                <pre className="mt-2 max-h-96 overflow-auto rounded-md border border-border bg-muted p-3 text-xs">
                    <code>{figure.source}</code>
                </pre>
            )}
        </figure>
    );
}

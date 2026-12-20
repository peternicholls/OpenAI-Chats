import { useTheme } from "next-themes";
import { ChartGallery } from "../../charts/ChartGallery";
import type { GallerySegment } from "@/types";

export function TranscriptGallery({ segment }: { segment: GallerySegment }) {
    const { resolvedTheme } = useTheme();
    const dark = resolvedTheme === "dark";
    const { title, reconstructed, slides } = segment.gallery;
    return (
        <ChartGallery
            title={title}
            dark={dark}
            source={segment.source}
            selectionLabel={reconstructed ? "Select chart type" : "Choose chart type"}
            note={reconstructed ? "Illustrative data · Reconstructed" : "Illustrative data"}
            slides={slides.map((slide, i) => ({
                label: slide.label,
                detail: slide.detail,
                src: dark ? slide.dark_image_url : slide.image_url,
                filename: `${i + 1}-${slide.label.replace(/[^a-z0-9]+/gi, "-")}.svg`,
                observations: slide.observations,
            }))}
        />
    );
}

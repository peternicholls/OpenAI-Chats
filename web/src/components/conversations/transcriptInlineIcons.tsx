import type { Parent, Root } from "mdast";
import { icons } from "./transcriptIcons";

const tones: Record<string, string> = {
    success: "text-emerald-700 dark:text-emerald-400",
    warning: "text-amber-700 dark:text-amber-400",
    danger: "text-red-700 dark:text-red-400",
    info: "text-blue-700 dark:text-blue-400",
    secondary: "text-muted-foreground",
    primary: "text-foreground",
};
const sizes: Record<string, number> = {
    xs: 12, sm: 14, md: 16, lg: 20, xl: 24, "2xl": 28, "3xl": 32,
};

// Recognise only self-closing icons with literal attributes.
export function remarkTranscriptIcons() {
    function visit(parent: Parent) {
        for (let i = 0; i < parent.children.length; i++) {
            const node = parent.children[i];
            if ("children" in node) visit(node);
            if (node.type !== "html") continue;
            const match = /^<icon((?:\s+(?:name|color|size)="[a-z0-9-]{1,40}")+)\s*\/\s*>$/i.exec(node.value.trim());
            if (!match) continue;
            const fields = Object.fromEntries(
                Array.from(match[1].matchAll(/\s+(name|color|size)="([a-z0-9-]{1,40})"/g),
                    item => [item[1], item[2]])
            );
            if (!fields.name) continue;
            parent.children.splice(i, 1, {
                type: "text",
                value: "",
                data: {
                    hName: "span",
                    hProperties: {
                        "data-icon-name": fields.name,
                        "data-icon-color": fields.color ?? "",
                        "data-icon-size": fields.size ?? "",
                    },
                },
            });
        }
    }
    return (tree: Root) => visit(tree);
}

export function TranscriptInlineIcon({ name, color, size }: {
    name: string; color?: string; size?: string;
}) {
    const Icon = Object.hasOwn(icons, name) ? icons[name] : null;
    if (!Icon) return <span>[Icon: {name}]</span>;
    return <Icon
        role="img"
        aria-label={name.replaceAll("-", " ")}
        className={`inline-block shrink-0 align-[-0.15em] ${tones[color ?? ""] ?? "text-muted-foreground"}`}
        size={sizes[size ?? ""] ?? 16}
    />;
}

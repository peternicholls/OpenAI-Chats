import { badgeClasses } from "./transcriptBadges";
import { icons } from "./transcriptIcons";
import { CalendarClock, ImageIcon } from "lucide-react";
import type { LayoutNode } from "@/types";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { TranscriptChart } from "./TranscriptChart";
import { TranscriptFigure } from "./TranscriptFigure";
import { FallbackBlock } from "./FallbackBlock";

const surfaces: Record<string, string> = {
    surface: "bg-muted/80 dark:bg-[#303030]",
    "surface-secondary": "bg-[#f3f4f6] dark:bg-black",
    "surface-tertiary": "bg-[#e5e7eb] dark:bg-[#212121]",
};

const radii: Record<string, string> = {
    "left-md": "rounded-l-md",
    "right-md": "rounded-r-md",
    sm: "rounded-sm",
    md: "rounded-md",
    lg: "rounded-lg",
    xl: "rounded-xl",
    full: "rounded-full",
};
const aligns: Record<string, string> = {
    start: "flex-start",
    center: "center",
    end: "flex-end",
    stretch: "stretch",
    baseline: "baseline",
    between: "space-between",
};
const tones: Record<string, string> = {
    success: "text-emerald-700 dark:text-emerald-400",
    warning: "text-amber-800 dark:text-amber-400",
    danger: "text-red-700 dark:text-red-400",
    info: "text-blue-700 dark:text-blue-400",
    secondary: "text-muted-foreground",
    tertiary: "text-muted-foreground",
};

function isTextCard(node: LayoutNode) {
    return (
        node.kind === "box" &&
        node.border &&
        !node.width?.endsWith("px") &&
        node.children?.some((child) => child.kind === "title") &&
        node.children.every((child) => ["caption", "title", "text", "markdown"].includes(child.kind))
    );
}

function containsFigure(node: LayoutNode): boolean {
    return node.kind === "figure" || Boolean(node.children?.some(containsFigure));
}

export function TranscriptLayout({ node }: { node: LayoutNode }) {
    if (node.kind === "chart" && node.chart) return <TranscriptChart chart={node.chart} />;
    if (node.kind === "automation")
        return (
            <div className="flex items-center gap-3 rounded-xl border border-border bg-card p-4">
                <CalendarClock className="shrink-0 text-muted-foreground" size={22} aria-hidden />
                <div className="min-w-0">
                    <div className="font-medium text-sm">Scheduled automation</div>
                    <div className="text-xs text-muted-foreground">
                        Archived reference · Live status unavailable
                    </div>
                </div>
            </div>
        );
    if (node.kind === "markdown") return <MarkdownRenderer layout text={node.text ?? ""} />;
    if (node.kind === "figure" && node.image_url) {
        return (
            <TranscriptFigure
                width={node.width}
                figure={{
                    kind: "figure",
                    image_url: node.image_url,
                    description: node.description ?? "Diagram",
                    dark_image_url: node.dark_image_url,
                    spaced_url: node.spaced_url,
                    dark_spaced_url: node.dark_spaced_url,
                    source: node.source,
                }}
            />
        );
    }
    if (node.kind === "unavailable") {
        return <FallbackBlock label={node.text ?? "Unsupported diagram"} text={node.source ?? ""} />;
    }
    if (node.kind === "image-request")
        return (
            <div className="flex items-start gap-2 rounded-md bg-muted/60 p-3 text-xs text-muted-foreground">
                <ImageIcon className="shrink-0" size={16} />
                <span>Image not in export · {node.description}</span>
            </div>
        );
    if (node.kind === "divider")
        return (
            <hr
                className={
                    node.color === "strong" ? "my-2 w-full border-foreground/25" : "w-full border-border"
                }
            />
        );
    if (node.kind === "spacer") return <span className="flex-1" />;
    if (node.kind === "icon") {
        const Icon = icons[node.icon ?? ""];
        return Icon ? (
            <Icon
                data-connector={
                    ["arrow-up", "arrow-down", "arrow-down-up"].includes(node.icon ?? "")
                        ? "vertical"
                        : undefined
                }
                className={`shrink-0 ${tones[node.color ?? ""] ?? "text-muted-foreground"}`}
                size={node.size === "xl" ? 24 : node.size === "lg" ? 20 : node.size === "xs" ? 12 : 16}
                role="img"
                aria-label={node.icon?.replaceAll("-", " ")}
            />
        ) : null;
    }
    const children = node.children?.map((child, index) => <TranscriptLayout key={index} node={child} />);
    if (node.kind === "table")
        return (
            <div className="min-w-0 overflow-x-auto">
                <table className="w-full text-sm">
                    <tbody>{children}</tbody>
                </table>
            </div>
        );
    if (node.kind === "table-row") return <tr className="border-b border-border last:border-0">{children}</tr>;
    if (node.kind === "table-cell")
        return (
            <td
                className="px-2 py-2 align-top first:pl-0 last:pr-0"
                style={{
                    width: node.width ?? undefined,
                    textAlign: node.align === "end" ? "end" : node.align === "center" ? "center" : "start",
                }}
            >
                {children}
            </td>
        );
    if (node.kind === "button") {
        // Archived chat actions must never dispatch another conversation turn.
        return (
            <button
                disabled
                type="button"
                title="Archived action"
                className={`inline-flex shrink-0 items-center justify-center gap-1.5 rounded-full border text-sm font-medium text-muted-foreground ${node.variant === "ghost" ? "border-transparent" : "border-border"} ${node.size === "sm" ? "min-h-7 px-3" : "min-h-9 px-4"}`}
            >
                {node.children?.map((child, i) =>
                    child.kind === "markdown" ? (
                        <span key={i}>{child.text}</span>
                    ) : (
                        <TranscriptLayout key={i} node={child} />
                    ),
                )}
            </button>
        );
    }
    if (node.kind === "list")
        return (
            <ol className="ml-3 list-decimal border-l border-border pl-5 marker:font-semibold">
                {children?.map((child, i) => (
                    <li key={i} style={{ paddingBlock: (node.gap ?? 2) * 2 }}>
                        {child}
                    </li>
                ))}
            </ol>
        );
    if (node.kind === "badge" && node.children?.every((child) => child.kind === "markdown")) {
        return (
            <span data-badge={node.color ?? "secondary"} className={badgeClasses(node.color)}>
                {node.children.map((child) => child.text).join(" ")}
            </span>
        );
    }
    if (["title", "badge", "text", "caption"].includes(node.kind)) {
        const size =
            node.kind === "title"
                ? node.size === "3xl"
                    ? "text-3xl"
                    : node.size === "2xl"
                      ? "text-2xl"
                      : "text-lg"
                : node.size === "2xs"
                  ? "text-[11px]"
                  : node.size === "xs" || node.size === "sm" || node.kind === "caption"
                    ? "text-xs"
                    : "text-sm";
        const tone = tones[node.color ?? ""] ?? (node.kind === "caption" ? "text-muted-foreground" : "");
        return (
            <div
                data-layout={node.kind}
                className={`${size} ${tone} ${node.children?.some((child) => child.kind === "icon") ? "flex items-center gap-1" : ""} ${node.textalign === "end" ? "[&_p]:whitespace-nowrap" : ""} tabular-nums [&>div]:text-inherit [&>div]:text-[length:inherit] ${node.kind === "badge" ? "rounded-md border px-2" : ""}`}
                style={{
                    width: node.width ?? undefined,
                    flexShrink: node.width || node.textalign === "end" ? 0 : undefined,
                    whiteSpace: node.textalign === "end" ? "nowrap" : undefined,
                    color: node.color?.startsWith("#") ? node.color : undefined,
                    textAlign:
                        node.textalign === "center" ||
                        node.textalign === "start" ||
                        node.textalign === "end" ||
                        node.textalign === "left" ||
                        node.textalign === "right"
                            ? node.textalign
                            : undefined,
                    fontWeight:
                        node.weight === "bold"
                            ? 700
                            : node.kind === "title" || node.weight === "semibold"
                              ? 600
                              : node.weight === "medium"
                                ? 500
                                : undefined,
                }}
            >
                {children}
            </div>
        );
    }
    const grid = node.kind === "grid";
    const pairedFigures =
        grid &&
        node.columns === 2 &&
        node.children?.length === 2 &&
        node.children.every(
            (child) =>
                containsFigure(child) ||
                child.children?.some((box) =>
                    box.children?.some((item) => item.kind === "icon" || item.kind === "image-request"),
                ),
        );
    const row = node.kind === "row";
    const actionRow =
        row &&
        node.children?.some(
            (child) => child.kind === "col" && child.children?.some((button) => button.kind === "button"),
        );
    const iconList =
        node.kind === "box" &&
        node.children?.some((child) => child.kind === "divider") &&
        node.children.every(
            (child) =>
                child.kind === "divider" || (child.kind === "row" && child.children?.[0]?.kind === "icon"),
        );
    const textCard = isTextCard(node);
    const cardStack =
        node.kind === "box" && (node.children?.length ?? 0) > 1 && node.children?.every(isTextCard);
    const padding = textCard ? 16 : (node.padding ?? (node.kind === "card" ? 4 : 0)) * 4;
    const custom = node.background?.startsWith("#");
    return (
        <div
            data-layout={node.kind}
            className={[
                "min-w-0 wrap-anywhere",
                node.clip ? "overflow-hidden" : "",
                node.wrap ? "flex-wrap" : "",
                row &&
                node.children?.some((child) => child.kind === "badge") &&
                node.children.some((child) => child.kind === "markdown")
                    ? "flex-wrap"
                    : "",
                actionRow
                    ? "@container/actions flex-wrap [&>div:nth-last-child(2)]:min-w-[min(12rem,100%)]"
                    : "",
                node.kind === "col" ? "@max-[320px]/actions:w-full @max-[320px]/actions:flex-row" : "",
                row && node.children?.every((child) => child.kind === "button") ? "flex-wrap" : "",
                iconList
                    ? "[&>hr]:my-2 [&>hr]:shrink-0 [&>div>svg]:size-5 [&>div>svg]:mt-0.5 [&_p]:mb-0 [&_p+p]:mt-1 [&_p]:leading-[1.65]"
                    : "",
                textCard
                    ? "[&>[data-layout=title]>div]:leading-snug [&>[data-layout=caption]]:text-[13px] [&_p]:text-pretty"
                    : "",
                grid ? "grid" : row ? "flex" : "flex flex-col [&>svg[data-connector=vertical]]:self-center",
                node.kind === "card"
                    ? "rounded-xl border border-border bg-card dark:bg-[#1b1b1b] dark:border-white/15"
                    : "",
                node.border ? "border border-border dark:border-white/15" : "",
                radii[node.radius ?? ""] ?? "",
                surfaces[node.background ?? ""] ?? "",
                node.kind === "grid-item"
                    ? "[&>[data-layout=box]:only-child]:grow [&>[data-layout=title]:last-child]:mt-auto"
                    : "",
                node.theme === "dark"
                    ? "text-slate-100 [&_div]:text-inherit"
                    : node.theme === "light" || (custom && node.background?.length === 7)
                      ? "text-slate-900 [&_div]:text-inherit [&_[data-layout=caption]]:text-slate-700"
                      : "",
            ].join(" ")}
            style={{
                gap: Math.max((node.gap ?? 2) * 4, cardStack ? 16 : textCard ? 6 : 0),
                paddingInlineStart: node.indent != null ? node.indent * 4 : padding,
                paddingInlineEnd: padding,
                minWidth: node.min_width ?? undefined,
                borderRadius: node.radius?.includes("px") ? node.radius : undefined,
                paddingBlockStart: iconList || cardStack ? Math.max(4, padding) : padding,
                paddingBlockEnd: cardStack ? Math.max(4, padding) : padding,
                width: node.width ?? undefined,
                height: node.height ?? undefined,
                borderWidth: node.border_width ?? undefined,
                borderColor: node.border_color ?? undefined,
                backgroundColor: custom ? node.background! : undefined,
                flex: node.flex ? 1 : undefined,
                flexShrink: node.width ? 0 : undefined,
                justifyContent: node.justify
                    ? aligns[node.justify]
                    : node.center || node.height
                      ? "center"
                      : undefined,
                alignItems: node.height && node.width ? "center" : aligns[node.align ?? ""],
                textAlign: !row && node.align === "center" ? "center" : undefined,
                gridTemplateColumns: pairedFigures
                    ? "repeat(auto-fit,minmax(min(100%, 16rem),1fr))"
                    : grid
                      ? `repeat(${Math.max(1, Math.min(4, node.columns ?? 1))}, minmax(0, 1fr))`
                      : undefined,
            }}
        >
            {children}
        </div>
    );
}

import { CitationList } from "./CitationList";
import { TranscriptAttachment } from "./TranscriptAttachment";
import { TranscriptFigure } from "./TranscriptFigure";
import { TranscriptGallery } from "./TranscriptGallery";
import { TranscriptWritingBlock } from "./TranscriptWritingBlock";
import { TranscriptWidget } from "./TranscriptWidget";
import { TranscriptLayout } from "./TranscriptLayout";
import type { ReactNode } from "react";
import type { Message, RenderSegment } from "@/types";

import { FallbackBlock } from "@/components/conversations/FallbackBlock";
import { MarkdownRenderer } from "@/components/conversations/MarkdownRenderer";
import { ThinkingBlock } from "@/components/conversations/ThinkingBlock";
import { TranscriptChart } from "@/components/conversations/TranscriptChart";
import { TranscriptTurn } from "./TranscriptTurn";
import { ToolBlock } from "@/components/conversations/ToolBlock";
import { getTurnRawText } from "@/components/conversations/turnContent";

function renderSegment(message: Message, segment: RenderSegment, index: number): ReactNode {
    if (segment.kind === "gallery") {
        const key = `segment-gallery-${index}`;
        const node = <TranscriptGallery key={key} segment={segment} />;
        return node;
    }
    if (segment.kind === "writing") return <TranscriptWritingBlock key={index} text={segment.text} />;
    if (segment.kind === "usage-filter" || segment.kind === "scenario" || segment.kind === "locations" || segment.kind === "checklist") {
        const key = `widget-${index}-${segment.title}`;
        const node = <TranscriptWidget key={key} segment={segment} />;
        return node;
    }
    if (segment.kind === "layout") return <TranscriptLayout key={index} node={segment.node} />;
    if (segment.kind === "figure") {
        const key = `segment-figure-${index}`;
        return <TranscriptFigure key={key} figure={segment} />;
    }

    if (segment.kind === "chart") {
        return <TranscriptChart key={`seg-chart-${index}`} chart={segment.chart} />;
    }

    if (segment.kind === "thinking") {
        return <ThinkingBlock key={`seg-thinking-${index}`} activityType={segment.activity_type} summary={segment.text} />;
    }

    if (segment.kind === "markdown") {
        return <MarkdownRenderer key={`seg-markdown-${index}`} text={segment.text} />;
    }

    if (segment.kind === "attachment") {
        const attachment = message.attachments[segment.attachment_index];
        if (!attachment) {
            return (
                <FallbackBlock
                    key={`seg-attachment-missing-${index}`}
                    label="Missing attachment"
                    text={`Attachment index ${segment.attachment_index} is not available in this message.`}
                />
            );
        }
        return <div key={`seg-attachment-${index}`}><TranscriptAttachment attachment={attachment} /></div>;
    }

    return (
        <FallbackBlock
            key={`seg-fallback-${index}`}
            label={segment.fallback_label}
            text={segment.text}
        />
    );
}

function renderMessageContribution(message: Message): ReactNode {
    // Assistant with segments — render them (ThinkingBlocks + markdown + attachments)
    if (message.segments && message.segments.length > 0) {
        return (
            <div className="space-y-3">
                {message.segments.map((segment, i) => renderSegment(message, segment, i))}
                <CitationList citations={message.citations} />
            </div>
        );
    }

    // Assistant with plain text content (legacy path)
    if (message.content) {
        return <MarkdownRenderer text={message.content} />;
    }

    return <ThinkingBlock activityType="reasoning" />;
}

function buildTurnPieces(messages: Message[]): Array<{ id: string; node: ReactNode }> {
    const pieces: Array<{ id: string; node: ReactNode }> = [];
    let toolClusterCount = 0;
    let toolClusterStartId: string | null = null;

    const flushToolCluster = () => {
        if (toolClusterCount === 0 || !toolClusterStartId) {
            return;
        }

        pieces.push({
            id: `tool-cluster-${toolClusterStartId}`,
            node: <ToolBlock count={toolClusterCount} />,
        });
        toolClusterCount = 0;
        toolClusterStartId = null;
    };

    for (const message of messages) {
        if (message.role === "tool") {
            toolClusterCount += 1;
            toolClusterStartId ??= message.id;
            continue;
        }

        flushToolCluster();
        pieces.push({ id: message.id, node: renderMessageContribution(message) });
    }

    flushToolCluster();
    return pieces;
}

export function AssistantTurn({ messages }: { messages: Message[] }) {
    const timestamp = messages.find((m) => m.create_time)?.create_time ?? null;
    const rawTurnText = getTurnRawText(messages);
    const pieces = buildTurnPieces(messages);

    if (pieces.length === 0) return null;

    return (
        <TranscriptTurn role="assistant" timestamp={timestamp} text={rawTurnText}>
            <div className="space-y-3">
                {pieces.map((p) => (
                    <div key={p.id}>{p.node}</div>
                ))}
            </div>
        </TranscriptTurn>
    );
}

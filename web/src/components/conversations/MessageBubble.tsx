"use client";

import { CitationList } from "./CitationList";
import { TranscriptAttachment } from "./TranscriptAttachment";

import { TranscriptFigure } from "./TranscriptFigure";
import { TranscriptGallery } from "./TranscriptGallery";
import { TranscriptWritingBlock } from "./TranscriptWritingBlock";
import { TranscriptWidget } from "./TranscriptWidget";
import { TranscriptLayout } from "./TranscriptLayout";
import { useState } from "react";
import type { ReactNode } from "react";
import { TranscriptChart } from "./TranscriptChart";
import type { Message, RenderSegment } from "@/types";


import { FallbackBlock } from "@/components/conversations/FallbackBlock";
import { MarkdownRenderer } from "@/components/conversations/MarkdownRenderer";
import { ThinkingBlock } from "@/components/conversations/ThinkingBlock";
import { TranscriptTurn } from "./TranscriptTurn";
import {
    getCollapsedUserPromptText,
    getMessageRawText,
    shouldCollapseLongUserPrompt,
} from "@/components/conversations/turnContent";

const ATTACHMENT_TOKEN_RE = /\[\[ATTACHMENT:(\d+)\]\]/g;

const plainTextBodyClassName = "whitespace-pre-wrap wrap-break-word text-[14px] leading-[1.55] text-foreground";

function renderAttachment(message: Message, index: number): ReactNode {
    const attachment = message.attachments[index];
    if (!attachment) {
        return null;
    }

    return <TranscriptAttachment attachment={attachment} />;
}

type RenderedPart =
    | { kind: "node"; node: ReactNode; key: string }
    | { kind: "attachment"; attachmentIndex: number; key: string };

function renderAttachmentGroup(message: Message, attachmentIndexes: number[], key: string): ReactNode {
    return (
        <div key={key} className="flex flex-wrap gap-3" data-testid="attachment-inline-group">
            {attachmentIndexes.map((attachmentIndex) => (
                <div key={`attachment-group-${attachmentIndex}`}>
                    {renderAttachment(message, attachmentIndex)}
                </div>
            ))}
        </div>
    );
}

function coalesceRenderedParts(message: Message, parts: RenderedPart[]): ReactNode[] {
    const coalesced: ReactNode[] = [];
    let pendingImageIndexes: number[] = [];
    let pendingGroupKey: string | null = null;

    const flushPendingImages = () => {
        if (pendingImageIndexes.length === 0 || pendingGroupKey === null) {
            return;
        }

        coalesced.push(renderAttachmentGroup(message, pendingImageIndexes, pendingGroupKey));
        pendingImageIndexes = [];
        pendingGroupKey = null;
    };

    for (const part of parts) {
        if (part.kind === "attachment" && message.attachments[part.attachmentIndex]?.type === "image") {
            pendingImageIndexes.push(part.attachmentIndex);
            pendingGroupKey ??= part.key;
            continue;
        }

        flushPendingImages();

        if (part.kind === "attachment") {
            coalesced.push(
                <div key={part.key}>
                    {renderAttachment(message, part.attachmentIndex)}
                </div>
            );
            continue;
        }

        coalesced.push(part.node);
    }

    flushPendingImages();
    return coalesced;
}

function renderLegacyContent(message: Message, textOverride?: string | null): ReactNode {
    if (!message.content && message.attachments.length === 0) {
        return <span className="text-sm italic text-muted-foreground">[No content]</span>;
    }

    const content = textOverride ?? message.content ?? "";
    const parts = content.split(ATTACHMENT_TOKEN_RE);
    const renderedParts: RenderedPart[] = [];
    const renderedAttachmentIndexes = new Set<number>();

    for (let index = 0; index < parts.length; index += 1) {
        const value = parts[index];
        if (!value) {
            continue;
        }

        if (index % 2 === 1) {
            const attachmentIndex = Number.parseInt(value, 10);
            renderedAttachmentIndexes.add(attachmentIndex);
            renderedParts.push({
                kind: "attachment",
                attachmentIndex,
                key: `attachment-${attachmentIndex}`,
            });
            continue;
        }

        renderedParts.push({
            kind: "node",
            key: `text-${index}`,
            node: (
                <div key={`text-${index}`} className={plainTextBodyClassName}>
                    {value}
                </div>
            ),
        });
    }

    if (message.attachments.length > 0 && renderedParts.length === 0) {
        return coalesceRenderedParts(
            message,
            message.attachments.map((_attachment, index) => ({
                kind: "attachment" as const,
                attachmentIndex: index,
                key: `attachment-only-${index}`,
            }))
        );
    }

    const trailingAttachments = message.attachments
        .map((attachment, index) => ({ attachment, index }))
        .filter(({ index }) => !renderedAttachmentIndexes.has(index));

    const rendered = coalesceRenderedParts(message, renderedParts);
    const trailingAttachmentParts: RenderedPart[] = trailingAttachments.map(({ index }) => ({
        kind: "attachment",
        attachmentIndex: index,
        key: `attachment-trailing-${index}`,
    }));

    return (
        <>
            {rendered}
            {coalesceRenderedParts(message, trailingAttachmentParts)}
        </>
    );
}

function renderSegmentPart(message: Message, segment: RenderSegment, index: number): RenderedPart {
    if (segment.kind === "gallery") {
        const key = `segment-gallery-${index}`;
        const node = <TranscriptGallery key={key} segment={segment} />;
        return {kind:"node",key,node};
    }
    if (segment.kind === "writing") {
        const key = `segment-writing-${index}`;
        return { kind: "node", key, node: <TranscriptWritingBlock key={key} text={segment.text} /> };
    }
    if (segment.kind === "usage-filter" || segment.kind === "scenario" || segment.kind === "locations" || segment.kind === "checklist") {
        const key = `widget-${index}-${segment.title}`;
        const node = <TranscriptWidget key={key} segment={segment} />;
        return { kind: "node", key, node };
    }
    if (segment.kind === "layout") {
        const key = `segment-layout-${index}`;
        return { kind: "node", key, node: <TranscriptLayout key={key} node={segment.node} /> };
    }
    if (segment.kind === "figure") {
        const key = `segment-figure-${index}`;
        return { kind: "node", key, node: <TranscriptFigure key={key} figure={segment} /> };
    }

    if (segment.kind === "chart") {
        const key = `segment-chart-${index}`;
        return { kind: "node", key, node: <TranscriptChart key={key} chart={segment.chart} /> };
    }

    if (segment.kind === "thinking") {
        // ThinkingBlocks are only meaningful on assistant turns; guard against
        // backend-emitted thinking segments leaking onto user/system messages.
        return {
            kind: "node",
            key: `segment-thinking-${index}`,
            node: message.role !== "assistant"
                ? null
                : <ThinkingBlock key={`segment-thinking-${index}`} activityType={segment.activity_type} summary={segment.text} />,
        };
    }

    if (segment.kind === "markdown") {
        return {
            kind: "node",
            key: `segment-markdown-${index}`,
            node: <MarkdownRenderer key={`segment-markdown-${index}`} text={segment.text} />,
        };
    }

    if (segment.kind === "attachment") {
        if (!message.attachments[segment.attachment_index]) {
            return {
                kind: "node",
                key: `segment-missing-attachment-${index}`,
                node: (
                    <FallbackBlock
                        key={`segment-missing-attachment-${index}`}
                        label="Missing attachment"
                        text={`Attachment index ${segment.attachment_index} is not available in this message.`}
                    />
                ),
            };
        }

        return {
            kind: "attachment",
            attachmentIndex: segment.attachment_index,
            key: `segment-attachment-${index}`,
        };
    }

    return {
        kind: "node",
        key: `segment-fallback-${index}`,
        node: (
            <FallbackBlock
                key={`segment-fallback-${index}`}
                label={segment.fallback_label}
                text={segment.text}
            />
        ),
    };
}

function renderContent(message: Message, textOverride?: string | null): ReactNode {
    if (message.segments && message.segments.length > 0) {
        return coalesceRenderedParts(
            message,
            message.segments.map((segment, index) => renderSegmentPart(message, segment, index))
        );
    }

    return renderLegacyContent(message, textOverride);
}

export function MessageBubble({
    message,
    enableLongPromptTruncation = true,
}: {
    message: Message;
    enableLongPromptTruncation?: boolean;
}) {
    const rawTurnText = getMessageRawText(message);
    // Allow truncation for user messages with no attachments, whether they have
    // segments or not — real messages always carry a single markdown segment.
    const isTextOnlyUserMessage =
        message.role === "user" &&
        message.attachments.length === 0 &&
        (!message.segments || message.segments.every((s) => s.kind === "markdown"));
    const collapsibleLongPrompt =
        isTextOnlyUserMessage &&
        shouldCollapseLongUserPrompt(message, enableLongPromptTruncation);
    const [isExpanded, setIsExpanded] = useState(false);
    const displayText = getCollapsedUserPromptText(message.content ?? "");
    const renderedBody =
        collapsibleLongPrompt && !isExpanded ? (
            <div className={plainTextBodyClassName}>{displayText}</div>
        ) : (
            renderContent(message)
        );

    return (
        <TranscriptTurn role={message.role} timestamp={message.create_time} text={rawTurnText}>
            <div className="space-y-3">
                {renderedBody}
                <CitationList citations={message.citations} />
            </div>
            {collapsibleLongPrompt && (
                <div className="mt-3">
                    <button
                        type="button"
                        className="text-sm font-medium text-primary underline-offset-4 hover:underline"
                        onClick={() => setIsExpanded((current) => !current)}
                    >
                        {isExpanded ? "Show less" : "Read more"}
                    </button>
                </div>
            )}
        </TranscriptTurn>
    );
}

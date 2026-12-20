"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ArrowLeft, Download, Star, Trash2 } from "lucide-react";
import { TagEditor } from "@/components/tags/TagEditor";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { ConversationDetail } from "@/types";

function formatDate(timestamp: number | null): string {
    if (!timestamp) return "Unknown";
    return new Date(timestamp * 1000).toLocaleDateString("en-GB", {
        year: "numeric",
        month: "long",
        day: "numeric",
    });
}

function isSameDay(t1: number | null, t2: number | null): boolean {
    if (!t1 || !t2) return false;
    const d1 = new Date(t1 * 1000);
    const d2 = new Date(t2 * 1000);
    return d1.getFullYear() === d2.getFullYear()
        && d1.getMonth() === d2.getMonth()
        && d1.getDate() === d2.getDate();
}

interface ConversationHeaderProps {
    conversation: ConversationDetail;
    onExport?: () => void;
    onDelete?: () => void;
    onToggleFavorite?: () => void;
    isFavorite?: boolean;
}

export function ConversationHeader({
    conversation,
    onExport,
    onDelete,
    onToggleFavorite,
    isFavorite,
}: ConversationHeaderProps) {
    const visibleMessageCount = conversation.visible_message_count ?? (conversation.messages
        ? conversation.messages.filter((m) => m.role === "user" || m.role === "assistant").length
        : conversation.message_count);

    return (
        <header className="mb-8 flex flex-col gap-3">
            <div className="flex items-center gap-2">
                <Tooltip>
                    <TooltipTrigger asChild>
                        <Link href="/">
                            <Button variant="ghost" size="icon" className="h-8 w-8" aria-label="Back to conversations">
                                <ArrowLeft className="h-4 w-4" />
                            </Button>
                        </Link>
                    </TooltipTrigger>
                    <TooltipContent>Back to conversations</TooltipContent>
                </Tooltip>
                <h1 className="text-[17px] font-bold tracking-[-0.015em] leading-[1.3] flex-1 line-clamp-2">
                    {conversation.title || "[Untitled]"}
                </h1>
                <div className="flex items-center gap-1.5">
                    {onToggleFavorite && (
                        <Tooltip>
                            <TooltipTrigger asChild>
                                <Button
                                    variant="ghost"
                                    size="icon"
                                    onClick={onToggleFavorite}
                                    aria-label={isFavorite ? "Remove from favorites" : "Add to favorites"}
                                    className={`h-8 w-8 ${isFavorite ? "text-yellow-500" : "text-muted-foreground"}`}
                                >
                                    <Star className={`h-4 w-4 ${isFavorite ? "fill-current" : ""}`} />
                                </Button>
                            </TooltipTrigger>
                            <TooltipContent>{isFavorite ? "Remove from favorites" : "Add to favorites"}</TooltipContent>
                        </Tooltip>
                    )}
                    {onExport && (
                        <Tooltip>
                            <TooltipTrigger asChild>
                                <Button variant="ghost" size="icon" onClick={onExport} aria-label="Export conversation" className="h-8 w-8 text-muted-foreground">
                                    <Download className="h-4 w-4" />
                                </Button>
                            </TooltipTrigger>
                            <TooltipContent>Export conversation</TooltipContent>
                        </Tooltip>
                    )}

                    {onDelete && (
                        <Button variant="ghost" size="icon" onClick={onDelete} aria-label="Delete conversation" className="h-8 w-8 text-destructive">
                            <Trash2 className="h-4 w-4" />
                        </Button>
                    )}
                </div>
            </div>
            <div className="flex flex-wrap items-center gap-x-1.5 gap-y-1 text-[12.5px] text-muted-foreground">
                <span>{formatDate(conversation.create_time)}</span>
                {conversation.update_time && !isSameDay(conversation.create_time, conversation.update_time) && (
                    <>
                        <span aria-hidden>·</span>
                        <span className="italic text-muted-foreground/70">Updated {formatDate(conversation.update_time)}</span>
                    </>
                )}
                <span aria-hidden>·</span>
                <span>{visibleMessageCount} messages</span>
                {conversation.model && (
                    <>
                        <span aria-hidden>·</span>
                        <span>{conversation.model}</span>
                    </>
                )}
            </div>
            <TagEditor
                conversationId={conversation.id}
                tags={conversation.tags}
            />
        </header>
    );
}

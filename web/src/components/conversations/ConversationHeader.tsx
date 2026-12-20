"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ArrowLeft, List, Download, Star, Trash2 } from "lucide-react";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { TagEditor } from "@/components/tags/TagEditor";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { ConversationDetail } from "@/types";

function formatDate(timestamp: number | null): string {
    if (!timestamp) return "Unknown";
    return new Date(timestamp * 1000).toLocaleString("en-GB", {
        year: "numeric",
        month: "long",
        day: "numeric", hour: "2-digit", minute: "2-digit",
    });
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
        <header className="border-b px-3 py-2 md:px-6 md:py-2.5">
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
                <h1 className="min-w-0 break-words text-base md:text-xl font-semibold tracking-[-0.015em] leading-[1.3] flex-1 line-clamp-2">
                    {conversation.title || "[Untitled]"}
                </h1>
                <div className="flex items-center gap-0.5">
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
                    <Popover>
                        <PopoverTrigger asChild>
                            <Button variant="ghost" size="icon" aria-label="Conversation details"
                                className="size-8 data-[state=open]:bg-accent">
                                <List />
                            </Button>
                        </PopoverTrigger>
                        <PopoverContent align="end" sideOffset={12} aria-label="Conversation details"
                            className="max-h-(--radix-popover-content-available-height) w-80 max-w-[calc(100vw-2rem)] overflow-auto rounded-2xl p-5 shadow-xl">
                            <h2 className="mb-4 text-sm font-semibold">Conversation details</h2>
                            <dl className="grid grid-cols-[auto_1fr] items-baseline gap-3 text-sm">
                                {[
                                    ["Created", formatDate(conversation.create_time)],
                                    ["Last updated", formatDate(conversation.update_time)],
                                    ["Model", conversation.model],
                                    ["Messages", visibleMessageCount],
                                    ["Conversation ID", conversation.id],
                                ].map(([label, value]) => value != null && (
                                    <div key={label} className="contents">
                                        <dt className="text-xs text-muted-foreground">{label}</dt>
                                        <dd className="min-w-0 text-right wrap-anywhere">{value}</dd>
                                    </div>
                                ))}
                            </dl>
                            <div className="mt-5 border-t pt-4">
                                <TagEditor conversationId={conversation.id} tags={conversation.tags} />
                            </div>
                        </PopoverContent>
                    </Popover>
                </div>
            </div>
        </header>
    );
}

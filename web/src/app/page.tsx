"use client";

import { Suspense, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { CONVERSATION_BATCH_SIZE, useAllConversations, useConversations } from "@/hooks/useConversations";
import { useSettings } from "@/hooks/useSettings";
import { ConversationCard } from "@/components/conversations/ConversationCard";
import { VirtualizedConversationList } from "@/components/conversations/VirtualizedConversationList";
import { Pagination } from "@/components/common/Pagination";
import { ConversationListSkeleton } from "@/components/conversations/ConversationListSkeleton";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import { ArrowUpDown, Download, X, List } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/services/api";
import type { SortField, SortOrder, ExportFormatCode } from "@/types";

const DEFAULT_PAGE_SIZE = Number(process.env.NEXT_PUBLIC_PAGE_SIZE) || 20;

const EXPORT_FORMATS: { value: ExportFormatCode; label: string }[] = [
  { value: "md", label: "Markdown" },
  { value: "json", label: "JSON" },
  { value: "yaml", label: "YAML" },
  { value: "html", label: "HTML" },
  { value: "csv", label: "CSV" },
  { value: "xlsx", label: "Excel" },
];

function ConversationsContent() {
  const searchParams = useSearchParams();
  const tagFilter = searchParams.get("tag") || undefined;

  const { data: settings } = useSettings();
  const pageSize = settings?.items_per_page ?? DEFAULT_PAGE_SIZE;

  const [sortBy, setSortBy] = useState<SortField>("date");
  const [order, setOrder] = useState<SortOrder>("desc");
  const [offset, setOffset] = useState(0);
  const [selectMode, setSelectMode] = useState(false);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [isExporting, setIsExporting] = useState(false);
  const [viewAllMode, setViewAllMode] = useState(false);
  const [traversal, setTraversal] = useState(0);
  const [activeTag, setActiveTag] = useState(tagFilter);

  const resetListPosition = () => {
    setOffset(0);
    setTraversal((previous) => previous + 1);
  };

  if (activeTag !== tagFilter) {
    setActiveTag(tagFilter);
    resetListPosition();
  }

  const filters = { sortBy, order, tag: tagFilter };
  const paged = useConversations({ ...filters, limit: pageSize, offset }, !viewAllMode);
  const all = useAllConversations(filters, viewAllMode, traversal);
  const allPages = all.data?.pages;
  const loadedItems = useMemo(() => allPages?.flatMap((page) => page.items) ?? [], [allPages]);
  const items = viewAllMode ? loadedItems : paged.data?.items ?? [];
  const activeQuery = viewAllMode ? all : paged;
  const showLoadError = viewAllMode ? all.isError && !all.data : paged.isError;
  const loadMore = () => {
    void all.fetchNextPage({ cancelRefetch: false });
  };

  const handleSelectChange = (id: string, selected: boolean) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (selected) {
        next.add(id);
      } else {
        next.delete(id);
      }
      return next;
    });
  };

  const handleSelectAll = () => {
    const allIds = items.map((c) => c.id);
    const allSelected = allIds.every((id) => selectedIds.has(id));
    if (allSelected) {
      setSelectedIds((prev) => {
        const next = new Set(prev);
        allIds.forEach((id) => next.delete(id));
        return next;
      });
    } else {
      setSelectedIds((prev) => {
        const next = new Set(prev);
        allIds.forEach((id) => next.add(id));
        return next;
      });
    }
  };

  const handleCancelSelect = () => {
    setSelectMode(false);
    setSelectedIds(new Set());
  };

  const handleBatchExport = async (format: ExportFormatCode) => {
    if (selectedIds.size === 0) return;
    setIsExporting(true);
    try {
      const blob = await api.exportBatch(Array.from(selectedIds), format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `export_${selectedIds.size}_conversations.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      toast.success(`Exported ${selectedIds.size} conversations`);
      handleCancelSelect();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Export failed";
      toast.error(message);
    } finally {
      setIsExporting(false);
    }
  };

  const allLoadedSelected = items.length > 0 && items.every((c) => selectedIds.has(c.id));

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Conversations</h1>
        <div className="flex items-center gap-2">
          {(viewAllMode || (!selectMode && (paged.data?.total ?? 0) > CONVERSATION_BATCH_SIZE)) && (
            <Button
              variant={viewAllMode ? "default" : "outline"}
              size="sm"
              onClick={() => {
                setViewAllMode(!viewAllMode);
                resetListPosition();
              }}
              title={viewAllMode ? "Switch to paginated view" : "View all (virtualized)"}
            >
              <List className="h-4 w-4 mr-1" />
              {viewAllMode ? "Pages" : "All"}
            </Button>
          )}
          {selectMode ? (
            <>
              <div className="flex items-center gap-2 mr-2">
                <Checkbox
                  checked={allLoadedSelected}
                  disabled={items.length === 0}
                  onCheckedChange={() => handleSelectAll()}
                  aria-label={viewAllMode ? "Select loaded conversations" : "Select all on page"}
                />
                {viewAllMode && <span className="text-sm">Select loaded</span>}
                <span className="text-sm text-muted-foreground">
                  {selectedIds.size} selected
                </span>
              </div>
              <Select
                value=""
                onValueChange={(v) => handleBatchExport(v as ExportFormatCode)}
                disabled={selectedIds.size === 0 || isExporting}
              >
                <SelectTrigger className="w-[140px]">
                  <Download className="h-4 w-4 mr-2" />
                  <SelectValue placeholder="Export" />
                </SelectTrigger>
                <SelectContent>
                  {EXPORT_FORMATS.map((f) => (
                    <SelectItem key={f.value} value={f.value}>
                      {f.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button variant="ghost" size="icon" onClick={handleCancelSelect}>
                <X className="h-4 w-4" />
              </Button>
            </>
          ) : (
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setSelectMode(true)}
              >
                Select
              </Button>
              <Select value={sortBy} onValueChange={(value) => {
                setSortBy(value as SortField);
                resetListPosition();
              }}>
                <SelectTrigger className="w-[140px]">
                  <SelectValue placeholder="Sort by" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="date">Date</SelectItem>
                  <SelectItem value="title">Title</SelectItem>
                  <SelectItem value="messages">Messages</SelectItem>
                </SelectContent>
              </Select>
              <Button
                variant="outline"
                size="icon"
                onClick={() => {
                  setOrder(order === "desc" ? "asc" : "desc");
                  resetListPosition();
                }}
                title={`Sort ${order === "desc" ? "ascending" : "descending"}`}
              >
                <ArrowUpDown className="h-4 w-4" />
              </Button>
            </>
          )}
        </div>
      </div>

      {showLoadError ? (
        <div className="flex min-h-[50vh] flex-col items-center justify-center gap-4">
          <div role="alert" className="text-center">
            <p className="text-destructive">Failed to load conversations</p>
            <p className="whitespace-pre-line text-sm text-muted-foreground">
              {activeQuery.error?.message}
            </p>
          </div>
          <Button onClick={() => activeQuery.refetch()} variant="outline">Retry</Button>
        </div>
      ) : activeQuery.isPending ? (
        <ConversationListSkeleton />
      ) : items.length > 0 ? (
        <>
          {viewAllMode ? (
            <>
              <VirtualizedConversationList
                key={traversal}
                conversations={items}
                selectable={selectMode}
                selectedIds={selectedIds}
                onSelectChange={handleSelectChange}
                loadMore={all.hasNextPage && !all.isFetching && !all.isError ? loadMore : undefined}
              />
              {all.isFetchingNextPage && <p role="status">Loading more conversations…</p>}
              {all.isError && (
                <div className="mt-2 flex items-center gap-3">
                  <p role="alert" className="whitespace-pre-line text-sm text-destructive">
                    {all.error.message}
                  </p>
                  <Button
                    variant="outline"
                    onClick={() => all.isFetchNextPageError ? loadMore() : void all.refetch()}
                  >
                    Retry
                  </Button>
                </div>
              )}
            </>
          ) : (
            <>
              <div className="grid gap-3">
                {items.map((conversation) => (
                  <ConversationCard
                    key={conversation.id}
                    conversation={conversation}
                    selectable={selectMode}
                    isSelected={selectedIds.has(conversation.id)}
                    onSelectChange={handleSelectChange}
                  />
                ))}
              </div>
              {paged.data && (
                <Pagination
                  total={paged.data.total}
                  offset={paged.data.offset}
                  limit={paged.data.limit}
                  onPageChange={setOffset}
                />
              )}
            </>
          )}
        </>
      ) : (
        <div className="flex flex-col items-center justify-center min-h-[50vh] gap-4 text-center">
          <p className="text-lg text-muted-foreground">No conversations yet</p>
          <p className="text-sm text-muted-foreground">
            Import a ChatGPT archive to get started
          </p>
          <Link href="/import">
            <Button>Import Archive</Button>
          </Link>
        </div>
      )}
    </div>
  );
}

export default function ConversationsPage() {
  return (
    <Suspense fallback={<ConversationListSkeleton />}>
      <ConversationsContent />
    </Suspense>
  );
}

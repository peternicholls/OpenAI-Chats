"use client";

import { ArrowUpDown } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import type { SearchSortField, SortField, SortOrder } from "@/types";

const labels = {
    relevance: "Relevance", date: "Initiated date", initiated_date: "Initiated date",
    updated_date: "Last updated date", title: "Title", messages: "Messages",
} satisfies Record<SortField | SearchSortField, string>;

export function DateSortControls<Field extends SortField | SearchSortField>({
    fields, value, order, onChange, onOrderChange,
}: {
    fields: readonly Field[];
    value: Field;
    order: SortOrder;
    onChange: (value: Field) => void;
    onOrderChange: (order: SortOrder) => void;
}) {
    const directionLabel = `Sort ${order === "desc" ? "ascending" : "descending"}`;
    return (
        <div className="flex items-center gap-2">
            <Select value={value} onValueChange={(value) => {
                const field = fields.find((field) => field === value);
                if (field) onChange(field);
            }}>
                <SelectTrigger aria-label="Sort by" className="w-44">
                    <SelectValue />
                </SelectTrigger>
                <SelectContent>
                    {fields.map((field) => <SelectItem key={field} value={field}>{labels[field]}</SelectItem>)}
                </SelectContent>
            </Select>
            {value !== "relevance" && (
                <Button variant="outline" size="icon" aria-label={directionLabel} title={directionLabel}
                    onClick={() => onOrderChange(order === "desc" ? "asc" : "desc")}>
                    <ArrowUpDown className="h-4 w-4" />
                </Button>
            )}
        </div>
    );
}

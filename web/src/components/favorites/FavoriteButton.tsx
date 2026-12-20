"use client";

import { useState } from "react";
import { Star } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useToggleFavorite } from "@/hooks/useFavorites";
import { cn } from "@/lib/utils";

interface FavoriteButtonProps {
    conversationId: string;
    isFavorite: boolean;
    onToggle?: (newState: boolean) => void;
    size?: "sm" | "default" | "icon";
    className?: string;
}

export function FavoriteButton({
    conversationId,
    isFavorite,
    onToggle,
    size = "icon",
    className,
}: FavoriteButtonProps) {
    const [optimisticFavorite, setOptimisticFavorite] = useState<boolean | null>(null);
    const { mutateAsync: toggleFavorite, isPending: isToggling } = useToggleFavorite();
    const effectiveFavorite = optimisticFavorite ?? isFavorite;
    const tooltipLabel = effectiveFavorite ? "Remove from favorites" : "Add to favorites";

    const handleClick = async (e: React.MouseEvent) => {
        e.preventDefault();
        e.stopPropagation();

        // Optimistic update
        const newState = !effectiveFavorite;
        setOptimisticFavorite(newState);

        try {
            const result = await toggleFavorite(conversationId);
            onToggle?.(result.is_favorite);
        } catch {
            toast.error("Failed to update favorite");
        } finally {
            setOptimisticFavorite(null);
        }
    };

    return (
        <Tooltip>
            <TooltipTrigger asChild>
                <Button
                    variant="ghost"
                    size={size}
                    onClick={handleClick}
                    disabled={isToggling}
                    className={cn("shrink-0", className)}
                    aria-label={tooltipLabel}
                >
                    <Star
                        className={cn(
                            "h-4 w-4 transition-colors",
                            effectiveFavorite
                                ? "text-yellow-500 fill-yellow-500"
                                : "text-muted-foreground"
                        )}
                    />
                </Button>
            </TooltipTrigger>
            <TooltipContent>{tooltipLabel}</TooltipContent>
        </Tooltip>
    );
}

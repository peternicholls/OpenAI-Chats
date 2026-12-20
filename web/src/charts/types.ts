export interface ChartData {
    chartType: "bar" | "line" | "scatter" | "pie";
    xKey?: string | null;
    nameKey?: string | null;
    valueKey?: string | null;
    layout?: "vertical" | null;
    xAxisLabel?: string | null;
    yAxisLabel?: string | null;
    yAxisMin?: number | null;
    yAxisMax?: number | null;
    series: {
        dataKey: string;
        label?: string | null;
        valueFormat?: "compact" | null;
        valueSuffix?: string | null;
        band?: { lowerKey: string; upperKey: string } | null;
    }[];
    data: Record<string, string | number>[];
}

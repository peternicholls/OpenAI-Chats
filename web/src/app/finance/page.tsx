"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { Input } from "@/components/ui/input";

export default function FinancePage() {
    const { data, isError } = useQuery({ queryKey: ["archive", "finance"], queryFn: () => api.financeTables() });
    const [search, setSearch] = useState("");
    return (
        <div className="mx-auto max-w-6xl space-y-6">
            <h1 className="text-2xl font-bold">Finance</h1>
            {!data ? <p>{isError ? "Could not read the finance records." : "Reading finance records…"}</p>
                : !data.length ? (
                    <div className="space-y-2 border-t pt-6">
                        <h2 className="font-semibold">No finance CSVs found</h2>
                        <p className="text-sm text-muted-foreground">
                            This view reads Charge History.csv, Payments Invoices.csv and Invoice Items.csv
                            from a Finance or Financial folder in the export.
                        </p>
                    </div>
                ) : <Input value={search} onChange={e => setSearch(e.target.value)}
                    aria-label="Search finance records" placeholder="Search finance records" />}
            {data?.map((table, index) => {
                if (table.error) return <p key={index}>Could not read {table.label}.</p>;
                const rows = table.rows.filter(row => Object.values(row).some(value =>
                    value?.toLowerCase().includes(search.toLowerCase())));
                return (
                    <section key={index} className="space-y-3">
                        <h2 className="font-semibold">{table.label} ({rows.length})</h2>
                        {!table.totals ? <p>Totals unavailable. Check the amounts and currencies in the CSV.</p>
                            : !search && table.rows.length > 0 && (
                                <div className="space-y-1 text-sm">
                                    <p className="text-muted-foreground">Totals in the units used by the CSV</p>
                                    {Object.entries(table.totals).map(([currency, values]) => (
                                        <p key={currency} className="flex flex-wrap gap-4">
                                            <strong>{currency}</strong>
                                            {Object.entries(values).map(([field, value]) => (
                                                <span key={field} className="capitalize">{field.replaceAll("_", " ")} {value}</span>
                                            ))}
                                        </p>
                                    ))}
                                </div>
                            )}
                        <div className="max-h-96 overflow-auto">
                            <table className="w-full text-left text-sm whitespace-nowrap">
                                <thead className="sticky top-0 bg-muted"><tr>
                                    {table.columns.map(column => <th key={column} className="p-3">{column}</th>)}
                                </tr></thead>
                                <tbody>{rows.map((row, i) => <tr key={i} className="border-b">
                                    {table.columns.map(column => <td className="p-3" key={column}>{row[column]}</td>)}
                                </tr>)}</tbody>
                            </table>
                        </div>
                    </section>
                );
            })}
        </div>
    );
}

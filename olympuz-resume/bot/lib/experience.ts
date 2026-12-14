import { MISSING, type EmploymentPeriod } from "./types.js";

type Interval = { startMs: number; endMs: number };

const MONTH_MAP: Record<string, number> = {
  jan: 0,
  january: 0,
  feb: 1,
  february: 1,
  mar: 2,
  march: 2,
  apr: 3,
  april: 3,
  may: 4,
  jun: 5,
  june: 5,
  jul: 6,
  july: 6,
  aug: 7,
  august: 7,
  sep: 8,
  sept: 8,
  september: 8,
  oct: 9,
  october: 9,
  nov: 10,
  november: 10,
  dec: 11,
  december: 11,
};

function parseFlexibleDate(
  raw: string,
  asEnd: boolean,
  now: Date,
): number | null {
  const value = raw.trim();
  if (!value) return null;
  if (/^(present|current|now|ongoing)$/i.test(value)) {
    return now.getTime();
  }

  // MM/DD/YYYY or M/D/YYYY
  const us = value.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  if (us) {
    const month = Number(us[1]) - 1;
    const day = Number(us[2]);
    const year = Number(us[3]);
    return new Date(year, month, day).getTime();
  }

  // YYYY-MM-DD
  const iso = value.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  if (iso) {
    return new Date(
      Number(iso[1]),
      Number(iso[2]) - 1,
      Number(iso[3]),
    ).getTime();
  }

  // Month YYYY or Mon YYYY
  const my = value.match(/^([A-Za-z]+)\s+(\d{4})$/);
  if (my) {
    const month = MONTH_MAP[my[1].toLowerCase()];
    if (month === undefined) return null;
    const year = Number(my[2]);
    if (asEnd) {
      // last day of month
      return new Date(year, month + 1, 0).getTime();
    }
    return new Date(year, month, 1).getTime();
  }

  // YYYY only — not precise enough per Olympuz rules
  if (/^\d{4}$/.test(value)) return null;

  const parsed = Date.parse(value);
  if (Number.isNaN(parsed)) return null;
  return parsed;
}

function mergeIntervals(intervals: Interval[]): Interval[] {
  if (intervals.length === 0) return [];
  const sorted = [...intervals].sort((a, b) => a.startMs - b.startMs);
  const merged: Interval[] = [{ ...sorted[0] }];
  for (let i = 1; i < sorted.length; i++) {
    const current = sorted[i];
    const last = merged[merged.length - 1];
    if (current.startMs <= last.endMs) {
      last.endMs = Math.max(last.endMs, current.endMs);
    } else {
      merged.push({ ...current });
    }
  }
  return merged;
}

function formatDuration(totalMonths: number): string {
  const years = Math.floor(totalMonths / 12);
  const months = totalMonths % 12;
  const yearLabel = years === 1 ? "1 year" : `${years} years`;
  const monthLabel = months === 1 ? "1 month" : `${months} months`;
  return `${yearLabel} ${monthLabel}`;
}

function monthsBetween(startMs: number, endMs: number): number {
  if (endMs < startMs) return 0;
  const start = new Date(startMs);
  const end = new Date(endMs);
  let months =
    (end.getFullYear() - start.getFullYear()) * 12 +
    (end.getMonth() - start.getMonth());
  if (end.getDate() < start.getDate()) months -= 1;
  return Math.max(0, months);
}

export function summarizeCategory(
  periods: EmploymentPeriod[],
  category: "bpo" | "non_bpo",
  now: Date = new Date(),
): string {
  const selected = periods.filter((p) => p.category === category);
  if (selected.length === 0) return "0 years 0 months";

  const intervals: Interval[] = [];
  for (const period of selected) {
    const startMs = parseFlexibleDate(period.start, false, now);
    const endRaw =
      typeof period.end === "string" ? period.end : String(period.end);
    const endMs = parseFlexibleDate(endRaw, true, now);
    if (startMs === null || endMs === null) return MISSING;
    intervals.push({ startMs, endMs });
  }

  const merged = mergeIntervals(intervals);
  const totalMonths = merged.reduce(
    (sum, interval) => sum + monthsBetween(interval.startMs, interval.endMs),
    0,
  );
  return formatDuration(totalMonths);
}

export function isLikelyBpo(company: string, role = ""): boolean {
  const haystack = `${company} ${role}`.toLowerCase();
  const signals = [
    "bpo",
    "contact center",
    "call center",
    "shared services",
    "outsourcing",
    "customer service",
    "customer care",
    "teleperformance",
    "concentrix",
    "alorica",
    "taskus",
    "sutherland",
    "telus international",
    "telus",
    "foundever",
    "sykes",
    "expert global",
    "ibex",
    "afni",
    "vxi",
    "egs",
    "accenture operations",
  ];
  return signals.some((signal) => haystack.includes(signal));
}

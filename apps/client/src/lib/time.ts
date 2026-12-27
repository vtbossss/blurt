import { dateLocale, t } from '@/lib/i18n';

/** 84 becomes "1:24" */
export function clock(seconds: number): string {
  const whole = Math.floor(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
}

/** "7:42 pm", in the reader's own time */
export const timeOf = (iso: string) =>
  new Date(iso)
    .toLocaleTimeString(dateLocale(), { hour: 'numeric', minute: '2-digit' })
    .toLowerCase();

export function nearDay(
  iso: string,
  now = new Date(),
): 'today' | 'yesterday' | 'earlier' {
  const day = new Date(iso).toDateString();
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);
  if (day === now.toDateString()) return 'today';
  return day === yesterday.toDateString() ? 'yesterday' : 'earlier';
}

/** "Today", "Yesterday" or "24 December" */
export function dayOf(iso: string, now = new Date()): string {
  const near = nearDay(iso, now);
  if (near !== 'earlier') return t(`time.${near}`);
  const day = new Date(iso);
  return day.toLocaleDateString(dateLocale(), {
    day: 'numeric',
    month: 'long',
    year: day.getFullYear() === now.getFullYear() ? undefined : 'numeric',
  });
}

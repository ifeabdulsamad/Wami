"use client";

import { useCallback, useEffect, useState } from "react";

import { Icon } from "@/components/ui/BrandPrimitives";
import { fetchNotifications, markNotificationRead, type NotificationItem } from "@/lib/api";

export function NotificationBell({ inverted = false }: { inverted?: boolean }) {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const load = useCallback(async () => {
    const res = await fetchNotifications();
    if (res.ok) {
      setItems(res.items);
      setUnreadCount(res.unreadCount);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleMarkRead = useCallback(async (id: string) => {
    const res = await markNotificationRead(id);
    if (res.ok) {
      setItems((prev) =>
        prev.map((item) => (item.id === id ? { ...item, is_read: true } : item)),
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
    }
  }, []);

  return (
    <div className="relative">
      <button
        type="button"
        aria-label="Notifications"
        aria-expanded={open}
        onClick={() => {
          const next = !open;
          setOpen(next);
          if (next) void load();
        }}
        className={`relative inline-flex h-9 w-9 items-center justify-center rounded border-2 ${
          inverted
            ? "border-on-deep-forest/60 bg-deep-forest text-on-deep-forest hover:bg-emerald"
            : "border-deep-forest bg-surface text-deep-forest hover:bg-soft-sand"
        }`}
      >
        <Icon name="notifications" className="text-title-md" />
        {unreadCount > 0 ? (
          <span className="absolute -right-1.5 -top-1.5 inline-flex min-w-[18px] items-center justify-center rounded-full bg-nigerian-gold px-1 font-label text-[10px] font-bold text-deep-forest">
            {unreadCount > 9 ? "9+" : unreadCount}
          </span>
        ) : null}
      </button>

      {open ? (
        <div
          role="region"
          aria-label="Notifications list"
          className="absolute right-0 z-40 mt-2 w-80 max-w-[90vw] rounded-lg border-2 border-deep-forest bg-surface p-3 text-on-surface wami-card-shadow"
        >
          <div className="mb-2 flex items-center justify-between border-b border-outline-variant pb-2">
            <span className="font-headline text-title-md text-deep-forest">Notifications</span>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="font-label text-label-sm text-muted-text hover:text-deep-forest"
            >
              Close
            </button>
          </div>

          {items.length === 0 ? (
            <p className="py-4 text-center font-body text-body-sm text-muted-text">
              No notifications yet.
            </p>
          ) : (
            <ul className="flex max-h-72 flex-col gap-2 overflow-y-auto">
              {items.map((item) => (
                <li
                  key={item.id}
                  className={`rounded-md border p-2.5 ${
                    item.is_read
                      ? "border-outline-variant bg-warm-ivory"
                      : "border-deep-forest bg-gold-soft"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-label text-label-md text-deep-forest">{item.title}</p>
                    {!item.is_read ? (
                      <button
                        type="button"
                        onClick={() => void handleMarkRead(item.id)}
                        className="shrink-0 font-label text-label-sm text-emerald underline"
                      >
                        Mark read
                      </button>
                    ) : null}
                  </div>
                  <p className="mt-0.5 font-body text-body-sm text-muted-text">{item.message}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}

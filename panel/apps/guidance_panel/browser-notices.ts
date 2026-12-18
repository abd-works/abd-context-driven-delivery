// A browser notice is an error event the browser raises about itself, not a failure of the page: a ResizeObserver
// that could not deliver every size change within one frame delivers the rest in the next, and nothing is lost.
const NOTICES = [
  'ResizeObserver loop completed with undelivered notifications',
  'ResizeObserver loop limit exceeded',
];

export function isBrowserNotice(event: { error: unknown; message: string }): boolean {
  if (event.error) return false;
  return NOTICES.some((notice) => event.message.includes(notice));
}

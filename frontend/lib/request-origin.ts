export function isSameOrigin(request: Request): boolean {
  return (
    request.headers.get("origin") ===
    `${new URL(request.url).protocol}//${request.headers.get("host")}`
  );
}

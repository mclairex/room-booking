export type IconName =
  | "mail"
  | "lock"
  | "person"
  | "eye"
  | "check"
  | "calendar"
  | "room"
  | "alert"
  | "calendarCheck"
  | "calendarPlus"
  | "calendarX"
  | "chevronDown"
  | "chevronLeft"
  | "clock"
  | "sidebar"
  | "shield"
  | "close"
  | "door"
  | "help"
  | "list"
  | "logout"
  | "mapPin"
  | "plus"
  | "refresh"
  | "stopwatch"
  | "unavailable"
  | "users"
  | "warning";

export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {name === "mail" && (
        <>
          <rect x="3" y="5" width="18" height="14" rx="3" />
          <path d="m4 7 8 6 8-6" />
        </>
      )}
      {name === "lock" && (
        <>
          <rect x="5" y="10" width="14" height="11" rx="3" />
          <path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" />
        </>
      )}
      {name === "person" && (
        <>
          <circle cx="12" cy="8" r="4" />
          <path d="M5 21v-2a7 7 0 0 1 14 0v2" />
        </>
      )}
      {name === "eye" && (
        <>
          <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
          <circle cx="12" cy="12" r="3" />
        </>
      )}
      {name === "check" && <path d="m5 12 4 4L19 6" />}
      {name === "calendar" && (
        <>
          <rect x="3" y="5" width="18" height="16" rx="3" />
          <path d="M7 3v4m10-4v4M3 11h18m-13 5h2m4 0h2" />
        </>
      )}
      {name === "room" && (
        <>
          <rect x="3" y="4" width="18" height="13" rx="2" />
          <path d="M8 21h8m-4-4v4" />
        </>
      )}
      {name === "alert" && (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7.5v5.5m0 3.5h.01" />
        </>
      )}
      {name === "calendarPlus" && (
        <>
          <rect x="3" y="5" width="18" height="16" rx="3" />
          <path d="M7 3v4m10-4v4M3 11h18m-9 2.5v5M9.5 16h5" />
        </>
      )}
      {name === "calendarCheck" && (
        <>
          <rect x="3" y="5" width="18" height="16" rx="3" />
          <path d="M7 3v4m10-4v4M3 11h18" />
          <path d="m8.5 16 2.5 2.5 5-5" />
        </>
      )}
      {name === "calendarX" && (
        <>
          <rect x="3" y="5" width="18" height="16" rx="3" />
          <path d="M7 3v4m10-4v4M3 11h18" />
          <path d="m9.5 15.5 5 5m0-5-5 5" />
        </>
      )}
      {name === "clock" && (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </>
      )}
      {name === "chevronDown" && <path d="m6 9 6 6 6-6" />}
      {name === "chevronLeft" && <path d="m15 6-6 6 6 6" />}
      {name === "sidebar" && (
        <>
          <rect x="3" y="4" width="18" height="16" rx="3" />
          <path d="M9 4v16" />
        </>
      )}
      {name === "shield" && (
        <path d="M12 3 5 6v5c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6l-7-3Z" />
      )}
      {name === "close" && <path d="m6 6 12 12M18 6 6 18" />}
      {name === "door" && (
        <>
          <path d="M6 21V4a1 1 0 0 1 1-1h6v18" />
          <path d="M13 3l5 2v16" />
          <path d="M3 21h18" />
          <circle cx="10" cy="12" r=".6" fill="currentColor" stroke="none" />
        </>
      )}
      {name === "help" && (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.7m0 3.5h.01" />
        </>
      )}
      {name === "logout" && (
        <>
          <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
          <path d="m16 17 5-5-5-5" />
          <path d="M21 12H9" />
        </>
      )}
      {name === "list" && <path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" />}
      {name === "refresh" && <path d="M20 11a8 8 0 1 0-2.3 6.3M20 4v7h-7" />}
      {name === "mapPin" && (
        <>
          <path d="M12 21s7-6.5 7-12a7 7 0 1 0-14 0c0 5.5 7 12 7 12Z" />
          <circle cx="12" cy="9" r="2.5" />
        </>
      )}
      {name === "plus" && <path d="M12 5v14M5 12h14" />}
      {name === "stopwatch" && (
        <>
          <circle cx="12" cy="14" r="7.5" />
          <path d="M9.5 3h5M12 3v3.5m0 4V14m6-6 1.5-1.5" />
        </>
      )}
      {name === "unavailable" && (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="m5.7 5.7 12.6 12.6" />
        </>
      )}
      {name === "users" && (
        <>
          <circle cx="9" cy="8" r="3.5" />
          <path d="M3 20c0-3.5 2.5-6 6-6s6 2.5 6 6m1-15.5a3.5 3.5 0 0 1 0 7m2 3c2 1 3 3 3 5.5" />
        </>
      )}
      {name === "warning" && (
        <>
          <path d="M10.3 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.7 3.86a2 2 0 0 0-3.4 0Z" />
          <path d="M12 9v4m0 3h.01" />
        </>
      )}
    </svg>
  );
}

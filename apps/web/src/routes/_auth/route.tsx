import { Outlet, createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { getUser } from "@/functions/get-user";

const TAB_UNLOCK_KEY = "ms_tab_unlocked";

export const Route = createFileRoute("/_auth")({
  component: AuthLayout,
  beforeLoad: async () => {
    const session = await getUser();
    // Website-wide password gate is enforced at the server middleware layer;
    // Better Auth login is currently optional so Studio opens right after unlocking.
    return { session: session ?? null };
  },
});

function AuthLayout() {
  const [tabAuthorized, setTabAuthorized] = useState(false);

  useEffect(() => {
    let isUnlockedInTab = false;
    try {
      isUnlockedInTab = sessionStorage.getItem(TAB_UNLOCK_KEY) === "1";
    } catch {
      isUnlockedInTab = false;
    }

    if (isUnlockedInTab) {
      setTabAuthorized(true);
      return;
    }

    // Website was closed and reopened in a new tab/window: revoke the server session
    // and send the user back to /unlock to re-enter the password.
    const currentTarget = `${window.location.pathname}${window.location.search}${window.location.hash}`;
    const redirectParam =
      currentTarget && currentTarget !== "/"
        ? `?redirect=${encodeURIComponent(currentTarget)}`
        : "";
    fetch("/api/site-access/logout", {
      method: "POST",
      credentials: "include",
    })
      .catch(() => {})
      .finally(() => {
        window.location.replace(`/unlock${redirectParam}`);
      });
  }, []);

  if (!tabAuthorized) {
    return null;
  }

  return <Outlet />;
}

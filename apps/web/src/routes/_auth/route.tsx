import { Outlet, createFileRoute } from "@tanstack/react-router";

import { getUser } from "@/functions/get-user";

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
  return <Outlet />;
}

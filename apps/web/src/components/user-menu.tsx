import { Button } from "@manim-app/ui/components/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@manim-app/ui/components/dropdown-menu";
import { Skeleton } from "@manim-app/ui/components/skeleton";
import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { Lock, ShieldCheck } from "lucide-react";

import { authClient } from "@/lib/auth-client";
import { useTRPC } from "@/utils/trpc";

export default function UserMenu() {
  const navigate = useNavigate();
  const trpc = useTRPC();
  const { data: session, isPending } = authClient.useSession();
  const adminQuery = useQuery({
    ...trpc.siteAccess.isAdmin.queryOptions(),
    enabled: Boolean(session),
    retry: false,
  });

  if (isPending) {
    return <Skeleton className="h-9 w-24" />;
  }

  if (!session) {
    return (
      <Link to="/login">
        <Button variant="outline">Sign In</Button>
      </Link>
    );
  }

  async function handleLockWebsite() {
    await fetch("/api/site-access/logout", {
      method: "POST",
      credentials: "include",
    });
    window.location.assign("/unlock");
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger render={<Button variant="outline" />}>
        {session.user.name}
      </DropdownMenuTrigger>
      <DropdownMenuContent className="bg-card">
        <DropdownMenuGroup>
          <DropdownMenuLabel>My Account</DropdownMenuLabel>
          <DropdownMenuSeparator />
          <DropdownMenuItem>{session.user.email}</DropdownMenuItem>
          {adminQuery.data?.isAdmin && (
            <DropdownMenuItem
              onClick={() => {
                navigate({ to: "/admin/site-access" });
              }}
            >
              <ShieldCheck className="mr-2 h-4 w-4 text-blue-400" />
              Site Access Admin
            </DropdownMenuItem>
          )}
          <DropdownMenuItem onClick={handleLockWebsite}>
            <Lock className="mr-2 h-4 w-4" />
            Lock Website
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem
            variant="destructive"
            onClick={() => {
              authClient.signOut({
                fetchOptions: {
                  onSuccess: () => {
                    navigate({
                      to: "/login",
                    });
                  },
                },
              });
            }}
          >
            Sign Out
          </DropdownMenuItem>
        </DropdownMenuGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

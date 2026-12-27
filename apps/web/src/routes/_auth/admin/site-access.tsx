import { Button } from "@manim-app/ui/components/button";
import { Checkbox } from "@manim-app/ui/components/checkbox";
import { Input } from "@manim-app/ui/components/input";
import { Label } from "@manim-app/ui/components/label";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, createFileRoute } from "@tanstack/react-router";
import {
  ArrowLeft,
  Clock,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  Lock,
  LogOut,
  ShieldAlert,
  ShieldCheck,
  Users,
} from "lucide-react";
import { type FormEvent, useState } from "react";
import { toast } from "sonner";

import { useTRPC } from "@/utils/trpc";

export const Route = createFileRoute("/_auth/admin/site-access")({
  component: SiteAccessAdminPage,
});

function SiteAccessAdminPage() {
  const trpc = useTRPC();
  const queryClient = useQueryClient();

  const adminCheck = useQuery({
    ...trpc.siteAccess.isAdmin.queryOptions(),
    retry: false,
  });

  const isAdmin = adminCheck.data?.isAdmin === true;

  const statusQuery = useQuery({
    ...trpc.siteAccess.status.queryOptions(),
    enabled: isAdmin,
    retry: false,
  });

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [keepCurrentOnRotate, setKeepCurrentOnRotate] = useState(true);
  const [keepCurrentOnRevoke, setKeepCurrentOnRevoke] = useState(false);
  const [showCurrent, setShowCurrent] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [confirmRevokeAll, setConfirmRevokeAll] = useState(false);

  const changePasswordMutation = useMutation(
    trpc.siteAccess.changePassword.mutationOptions({
      onSuccess: (data) => {
        setCurrentPassword("");
        setNewPassword("");
        setConfirmPassword("");
        setFormError(null);
        if (data.keptCurrentSession) {
          toast.success("Website password updated. All other sessions were revoked.");
          queryClient.invalidateQueries({ queryKey: trpc.siteAccess.status.queryKey() });
        } else {
          toast.success("Website password updated. All sessions were revoked.");
          window.location.assign("/unlock");
        }
      },
      onError: (err) => {
        setFormError(err.message);
      },
    }),
  );

  const revokeAllMutation = useMutation(
    trpc.siteAccess.revokeAllSessions.mutationOptions({
      onSuccess: (data) => {
        setConfirmRevokeAll(false);
        if (data.keptCurrentSession) {
          toast.success("All other visitor sessions were revoked.");
          queryClient.invalidateQueries({ queryKey: trpc.siteAccess.status.queryKey() });
        } else {
          toast.success("All website sessions revoked. Redirecting to lock screen.");
          window.location.assign("/unlock");
        }
      },
      onError: (err) => {
        toast.error(err.message);
      },
    }),
  );

  async function handleLockThisBrowser() {
    await fetch("/api/site-access/logout", {
      method: "POST",
      credentials: "include",
    });
    window.location.assign("/unlock");
  }

  function handleChangePasswordSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setFormError(null);

    if (!currentPassword) {
      setFormError("Please enter the current website password.");
      return;
    }
    if (newPassword.length < 8) {
      setFormError("New password must be at least 8 characters long.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setFormError("New passwords do not match.");
      return;
    }

    changePasswordMutation.mutate({
      currentPassword,
      newPassword,
      keepCurrentSession: keepCurrentOnRotate,
    });
  }

  if (adminCheck.isLoading) {
    return (
      <main className="flex min-h-full items-center justify-center bg-slate-950 text-slate-300">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" />
        Checking administrator permissions...
      </main>
    );
  }

  if (!isAdmin) {
    return (
      <main className="flex min-h-full items-center justify-center bg-slate-950 px-4 text-slate-100">
        <div className="max-w-md rounded-2xl border border-red-500/30 bg-slate-900/70 p-8 text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-red-500/15 text-red-400">
            <ShieldAlert className="h-6 w-6" />
          </div>
          <h1 className="text-xl font-bold text-white">Administrator Access Required</h1>
          <p className="mt-2 text-sm text-slate-400">
            Your account is not authorized to manage website-wide password protection.
          </p>
          <Link to="/studio" className="mt-6 inline-block">
            <Button variant="outline" className="gap-2 border-white/15 bg-white/5 text-white">
              <ArrowLeft className="h-4 w-4" />
              Back to Studio
            </Button>
          </Link>
        </div>
      </main>
    );
  }

  const status = statusQuery.data;

  return (
    <main className="min-h-full bg-slate-950 text-slate-100">
      <div className="mx-auto max-w-4xl px-4 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              to="/studio"
              className="mb-2 inline-flex items-center gap-1 text-xs text-slate-400 hover:text-white"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Studio
            </Link>
            <h1 className="flex items-center gap-2.5 text-2xl font-bold text-white">
              <ShieldCheck className="h-6 w-6 text-blue-400" />
              Site Access Admin
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Manage the shared website password and revoke active visitor access sessions.
            </p>
          </div>
          <Button
            variant="outline"
            onClick={handleLockThisBrowser}
            className="gap-2 border-white/15 bg-white/5 text-slate-100 hover:bg-white/10"
          >
            <Lock className="h-4 w-4" />
            Lock This Browser
          </Button>
        </div>

        {/* Status Cards */}
        <div className="mt-6 grid gap-4 sm:grid-cols-4">
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="flex items-center gap-1.5 text-xs text-slate-400">
              <Users className="h-3.5 w-3.5 text-blue-400" />
              Active Sessions
            </div>
            <div className="mt-1 text-2xl font-bold text-white">
              {status ? status.activeSessionCount : "—"}
            </div>
          </div>

          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="flex items-center gap-1.5 text-xs text-slate-400">
              <KeyRound className="h-3.5 w-3.5 text-emerald-400" />
              Password Version
            </div>
            <div className="mt-1 text-2xl font-bold text-white">
              {status ? `v${status.passwordVersion}` : "—"}
            </div>
          </div>

          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="flex items-center gap-1.5 text-xs text-slate-400">
              <ShieldAlert className="h-3.5 w-3.5 text-amber-400" />
              Locked IPs
            </div>
            <div className="mt-1 text-2xl font-bold text-white">
              {status ? status.lockedIpCount : "—"}
            </div>
          </div>

          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-4">
            <div className="flex items-center gap-1.5 text-xs text-slate-400">
              <Clock className="h-3.5 w-3.5 text-cyan-400" />
              Last Updated
            </div>
            <div className="mt-1 truncate text-sm font-medium text-white">
              {status?.updatedAt ? new Date(status.updatedAt).toLocaleString() : "—"}
            </div>
            {status?.updatedByEmail && (
              <div className="mt-0.5 truncate text-[11px] text-slate-400">
                by {status.updatedByEmail}
              </div>
            )}
          </div>
        </div>

        {/* Change Shared Password */}
        <section className="mt-8 rounded-2xl border border-white/10 bg-slate-900/60 p-6">
          <h2 className="text-lg font-semibold text-white">Change Shared Access Password</h2>
          <p className="mt-1 text-sm text-slate-400">
            Changing the password immediately revokes all existing visitor sessions. Existing Better
            Auth user accounts are unaffected.
          </p>

          <form onSubmit={handleChangePasswordSubmit} className="mt-5 max-w-lg space-y-4">
            <div className="space-y-2">
              <Label htmlFor="current-site-password">Current Website Password</Label>
              <div className="relative">
                <Input
                  id="current-site-password"
                  type={showCurrent ? "text" : "password"}
                  autoComplete="current-password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  className="border-white/15 bg-slate-950/90 pr-10 text-white"
                />
                <button
                  type="button"
                  onClick={() => setShowCurrent((prev) => !prev)}
                  aria-label={showCurrent ? "Hide current password" : "Show current password"}
                  className="absolute top-1/2 right-2.5 -translate-y-1/2 text-slate-400 hover:text-white"
                >
                  {showCurrent ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="new-site-password">New Website Password (min 8 characters)</Label>
              <div className="relative">
                <Input
                  id="new-site-password"
                  type={showNew ? "text" : "password"}
                  autoComplete="new-password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="border-white/15 bg-slate-950/90 pr-10 text-white"
                />
                <button
                  type="button"
                  onClick={() => setShowNew((prev) => !prev)}
                  aria-label={showNew ? "Hide new password" : "Show new password"}
                  className="absolute top-1/2 right-2.5 -translate-y-1/2 text-slate-400 hover:text-white"
                >
                  {showNew ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="confirm-site-password">Confirm New Website Password</Label>
              <Input
                id="confirm-site-password"
                type={showNew ? "text" : "password"}
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="border-white/15 bg-slate-950/90 text-white"
              />
            </div>

            <label className="flex items-center gap-2.5 text-sm text-slate-300">
              <Checkbox
                checked={keepCurrentOnRotate}
                onCheckedChange={(checked) => setKeepCurrentOnRotate(checked === true)}
              />
              Keep my current browser unlocked with a fresh session
            </label>

            {formError && (
              <div
                role="alert"
                className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-200"
              >
                {formError}
              </div>
            )}

            <Button
              type="submit"
              disabled={changePasswordMutation.isPending}
              className="gap-2 bg-blue-600 text-white hover:bg-blue-500"
            >
              {changePasswordMutation.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Updating Password...
                </>
              ) : (
                <>
                  <KeyRound className="h-4 w-4" />
                  Update Password &amp; Revoke Sessions
                </>
              )}
            </Button>
          </form>
        </section>

        {/* Revoke All Sessions */}
        <section className="mt-6 rounded-2xl border border-red-500/25 bg-red-950/20 p-6">
          <h2 className="text-lg font-semibold text-white">Revoke All Visitor Sessions</h2>
          <p className="mt-1 text-sm text-slate-300">
            Force all visitors to re-enter the shared website password without changing it.
            Individual Better Auth accounts remain intact.
          </p>

          <label className="mt-4 flex items-center gap-2.5 text-sm text-slate-300">
            <Checkbox
              checked={keepCurrentOnRevoke}
              onCheckedChange={(checked) => setKeepCurrentOnRevoke(checked === true)}
            />
            Keep my current browser unlocked
          </label>

          <div className="mt-4 flex flex-wrap items-center gap-3">
            {!confirmRevokeAll ? (
              <Button
                type="button"
                variant="destructive"
                onClick={() => setConfirmRevokeAll(true)}
                className="gap-2"
              >
                <LogOut className="h-4 w-4" />
                Log Out All Visitors
              </Button>
            ) : (
              <>
                <Button
                  type="button"
                  variant="destructive"
                  disabled={revokeAllMutation.isPending}
                  onClick={() =>
                    revokeAllMutation.mutate({ keepCurrentSession: keepCurrentOnRevoke })
                  }
                  className="gap-2"
                >
                  {revokeAllMutation.isPending ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <LogOut className="h-4 w-4" />
                  )}
                  Confirm Revoke All Sessions
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setConfirmRevokeAll(false)}
                  className="border-white/15 bg-white/5 text-white"
                >
                  Cancel
                </Button>
              </>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}

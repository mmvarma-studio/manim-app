import { initTRPC, TRPCError } from "@trpc/server";

import type { Context } from "./context";

export const t = initTRPC.context<Context>().create();

export const router = t.router;

const enforceSiteAccess = t.middleware(({ ctx, type, next }) => {
  if (!ctx.siteAccess.valid) {
    throw new TRPCError({
      code: "UNAUTHORIZED",
      message: "Website access locked",
      cause: "SITE_LOCKED",
    });
  }
  if (type === "mutation" && !ctx.siteAccess.csrfValid) {
    throw new TRPCError({
      code: "FORBIDDEN",
      message: "Cross-origin request rejected",
    });
  }
  return next({ ctx });
});

export const publicProcedure = t.procedure.use(enforceSiteAccess);

export const protectedProcedure = publicProcedure.use(({ ctx, next }) => {
  if (!ctx.session) {
    throw new TRPCError({
      code: "UNAUTHORIZED",
      message: "Authentication required",
      cause: "No session",
    });
  }
  return next({
    ctx: {
      ...ctx,
      session: ctx.session,
    },
  });
});

export const siteAdminProcedure = protectedProcedure.use(({ ctx, next }) => {
  if (!ctx.siteAccess.isAdmin) {
    throw new TRPCError({
      code: "FORBIDDEN",
      message: "Administrator access required.",
    });
  }
  return next({ ctx });
});

import {
  MAX_SITE_PASSWORD_LENGTH,
  MIN_SITE_PASSWORD_LENGTH,
  buildClearSessionCookie,
  buildSessionCookie,
  getSiteAccessAdminSummary,
  revokeAllSiteAccessSessions,
  rotateSiteAccessPassword,
} from "@manim-app/auth/site-access";
import { TRPCError } from "@trpc/server";
import { z } from "zod";

import { protectedProcedure, router, siteAdminProcedure } from "../index";

export const siteAccessRouter = router({
  isAdmin: protectedProcedure.query(({ ctx }) => {
    return {
      isAdmin: ctx.siteAccess.isAdmin,
    };
  }),

  status: siteAdminProcedure.query(async ({ ctx }) => {
    return getSiteAccessAdminSummary(ctx.db);
  }),

  changePassword: siteAdminProcedure
    .input(
      z.object({
        currentPassword: z.string().min(1, "Current password is required").max(MAX_SITE_PASSWORD_LENGTH),
        newPassword: z
          .string()
          .min(MIN_SITE_PASSWORD_LENGTH, `New password must be at least ${MIN_SITE_PASSWORD_LENGTH} characters.`)
          .max(MAX_SITE_PASSWORD_LENGTH),
        keepCurrentSession: z.boolean().default(true),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const result = await rotateSiteAccessPassword(ctx.db, {
        currentPassword: input.currentPassword,
        newPassword: input.newPassword,
        adminEmail: ctx.session.user.email,
        ipHash: ctx.siteAccess.ipHash,
        keepCurrentSession: input.keepCurrentSession,
        userAgent: ctx.siteAccess.userAgent,
        ttlHours: ctx.siteAccess.ttlHours,
      });

      if (!result.ok) {
        if (result.reason === "locked_out") {
          throw new TRPCError({
            code: "TOO_MANY_REQUESTS",
            message: result.message,
          });
        }
        if (result.reason === "invalid_current_password") {
          throw new TRPCError({
            code: "UNAUTHORIZED",
            message: result.message,
          });
        }
        if (result.reason === "weak_password") {
          throw new TRPCError({
            code: "BAD_REQUEST",
            message: result.message,
          });
        }
        throw new TRPCError({
          code: "PRECONDITION_FAILED",
          message: result.message,
        });
      }

      if (result.newSession) {
        ctx.setCookie?.(
          buildSessionCookie(result.newSession.token, {
            maxAgeSec: result.newSession.maxAgeSec,
            secure: ctx.siteAccess.secureCookie,
          }),
        );
      } else {
        ctx.setCookie?.(buildClearSessionCookie(ctx.siteAccess.secureCookie));
      }

      return {
        ok: true,
        passwordVersion: result.passwordVersion,
        keptCurrentSession: Boolean(result.newSession),
      };
    }),

  revokeAllSessions: siteAdminProcedure
    .input(
      z.object({
        keepCurrentSession: z.boolean().default(false),
      }),
    )
    .mutation(async ({ ctx, input }) => {
      const result = await revokeAllSiteAccessSessions(ctx.db, {
        adminEmail: ctx.session.user.email,
        keepCurrentSession: input.keepCurrentSession,
        ipHash: ctx.siteAccess.ipHash,
        userAgent: ctx.siteAccess.userAgent,
        ttlHours: ctx.siteAccess.ttlHours,
      });

      if (!result.ok) {
        throw new TRPCError({
          code: "PRECONDITION_FAILED",
          message: "Website access is not configured.",
        });
      }

      if (result.newSession) {
        ctx.setCookie?.(
          buildSessionCookie(result.newSession.token, {
            maxAgeSec: result.newSession.maxAgeSec,
            secure: ctx.siteAccess.secureCookie,
          }),
        );
      } else {
        ctx.setCookie?.(buildClearSessionCookie(ctx.siteAccess.secureCookie));
      }

      return {
        ok: true,
        passwordVersion: result.passwordVersion,
        keptCurrentSession: Boolean(result.newSession),
      };
    }),
});

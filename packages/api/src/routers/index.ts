import { protectedProcedure, publicProcedure, router } from "../index";
import { jobsRouter } from "./jobs";
import { siteAccessRouter } from "./site-access";

export const appRouter = router({
  healthCheck: publicProcedure.query(() => {
    return "OK";
  }),
  privateData: protectedProcedure.query(({ ctx }) => {
    return {
      message: "This is private",
      user: ctx.session.user,
    };
  }),
  jobs: jobsRouter,
  siteAccess: siteAccessRouter,
});
export type AppRouter = typeof appRouter;

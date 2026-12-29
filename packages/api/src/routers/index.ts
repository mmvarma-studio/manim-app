import { protectedProcedure, publicProcedure, router } from "../index";
import {
  audioRouter,
  batchRouter,
  charactersRouter,
  mediaRouter,
  plannerRouter,
  pluginsRouter,
  projectsRouter,
  settingsRouter,
  telemetryRouter,
} from "./ecosystem";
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
  projects: projectsRouter,
  planner: plannerRouter,
  characters: charactersRouter,
  media: mediaRouter,
  audio: audioRouter,
  batch: batchRouter,
  plugins: pluginsRouter,
  telemetry: telemetryRouter,
  settings: settingsRouter,
});
export type AppRouter = typeof appRouter;

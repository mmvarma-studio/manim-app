import type { Session } from "@manim-app/auth";
import type { Database } from "@manim-app/db";

export type Context = {
  session: Session | null;
  db: Database;
};

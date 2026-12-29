import type { AppRouter } from "@manim-app/api/routers/index";
import { Toaster } from "@manim-app/ui/components/sonner";
import type { QueryClient } from "@tanstack/react-query";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";
import {
  HeadContent,
  Outlet,
  Scripts,
  createRootRouteWithContext,
  useRouterState,
} from "@tanstack/react-router";
import { TanStackRouterDevtools } from "@tanstack/react-router-devtools";
import type { TRPCOptionsProxy } from "@trpc/tanstack-react-query";

import Header from "../components/header";
import { I18nProvider } from "../i18n/use-i18n";

import appCss from "../index.css?url";
export interface RouterAppContext {
  trpc: TRPCOptionsProxy<AppRouter>;
  queryClient: QueryClient;
}

export const Route = createRootRouteWithContext<RouterAppContext>()({
  head: () => ({
    meta: [
      {
        charSet: "utf-8",
      },
      {
        name: "viewport",
        content: "width=device-width, initial-scale=1",
      },
      {
        title: "Universal Animation Studio — Zero-AI Deterministic Animation Ecosystem",
      },
    ],
    links: [
      {
        rel: "stylesheet",
        href: appCss,
      },
    ],
  }),

  component: RootDocument,
});

function RootDocument() {
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const isUnlockPage = pathname === "/unlock" || pathname === "/unlock/";
  const isFullScreenStudio = pathname === "/studio" || pathname === "/studio/";

  return (
    <html lang="en" className="dark">
      <head>
        <HeadContent />
      </head>
      <body className="bg-[#09090B] text-zinc-100 antialiased">
        <I18nProvider>
          {isUnlockPage || isFullScreenStudio ? (
            <div className={isUnlockPage ? "min-h-svh w-full" : "h-svh w-full overflow-hidden"}>
              <Outlet />
            </div>
          ) : (
            <div className="grid h-svh grid-rows-[auto_1fr]">
              <Header />
              <div className="min-h-0 overflow-y-auto">
                <Outlet />
              </div>
            </div>
          )}
          <Toaster richColors />
          {!isUnlockPage && !isFullScreenStudio && (
            <>
              <TanStackRouterDevtools position="bottom-left" />
              <ReactQueryDevtools position="bottom" buttonPosition="bottom-right" />
            </>
          )}
        </I18nProvider>
        <Scripts />
      </body>
    </html>
  );
}

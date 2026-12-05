import type { ComponentType } from "react";
import { createBrowserRouter } from "react-router";
import { AppShell } from "./components/AppShell";
import { RedirectIfAuthed, RequireAuth } from "./components/RequireAuth";
import { FullPageSpinner, RouteError } from "./components/States";
import DashboardPage from "./pages/DashboardPage";

/** Load each page's code on demand so the first visit downloads less. */
const page = (load: () => Promise<{ default: ComponentType }>) => async () => ({ Component: (await load()).default });

export const router = createBrowserRouter([
  {
    errorElement: <RouteError />,
    hydrateFallbackElement: <FullPageSpinner />,
    children: [
      {
        element: <RedirectIfAuthed />,
        children: [
          { path: "/login", lazy: page(() => import("./pages/LoginRoute")) },
          { path: "/register", lazy: page(() => import("./pages/RegisterRoute")) },
        ],
      },
      {
        element: <RequireAuth />,
        children: [
          {
            element: <AppShell />,
            children: [
              { index: true, element: <DashboardPage /> },
              { path: "subjects", lazy: page(() => import("./pages/SubjectsPage")) },
              { path: "subjects/:subject", lazy: page(() => import("./pages/SubjectPage")) },
              { path: "subjects/:subject/:topic", lazy: page(() => import("./pages/TopicPage")) },
              { path: "bookmarks", lazy: page(() => import("./pages/BookmarksPage")) },
              { path: "resume", lazy: page(() => import("./pages/ResumesPage")) },
              { path: "resume/:id", lazy: page(() => import("./pages/ResumeDetailPage")) },
              { path: "collections", lazy: page(() => import("./pages/CollectionsPage")) },
              { path: "collections/:id", lazy: page(() => import("./pages/CollectionPage")) },
              { path: "search", lazy: page(() => import("./pages/SearchPage")) },
              { path: "*", lazy: page(() => import("./pages/NotFoundPage")) },
            ],
          },
        ],
      },
    ],
  },
]);

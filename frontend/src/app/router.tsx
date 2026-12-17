import { Navigate, createBrowserRouter } from "react-router-dom";

import { OrganizerLayout } from "@/components/layouts/organizer-layout";
import { PublicLayout } from "@/components/layouts/public-layout";
import { ScannerLayout } from "@/components/layouts/scanner-layout";
import { ProtectedRoute } from "@/app/protected-route";
import { RouteError } from "@/app/route-error";
import { LoginPage } from "@/features/auth/routes/login-page";
import { RegisterPage } from "@/features/auth/routes/register-page";
import { HomePage } from "@/features/home/routes/home-page";
import { EventDetailPage } from "@/features/organizer/routes/event-detail-page";
import { EventsListPage } from "@/features/organizer/routes/events-list-page";
import { MembersPage } from "@/features/organizer/routes/members-page";
import { OrganizationsPage } from "@/features/organizer/routes/organizations-page";
import { ScannerHomePage } from "@/features/scanner/routes/scanner-home-page";

export const router = createBrowserRouter([
  {
    element: <PublicLayout />,
    errorElement: <RouteError />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "login", element: <LoginPage /> },
      { path: "register", element: <RegisterPage /> },
    ],
  },
  {
    element: <ProtectedRoute />,
    errorElement: <RouteError />,
    children: [
      {
        path: "organizer",
        element: <OrganizerLayout />,
        children: [
          { index: true, element: <OrganizationsPage /> },
          {
            path: ":organizationId",
            children: [
              { index: true, element: <Navigate to="events" replace /> },
              { path: "events", element: <EventsListPage /> },
              { path: "events/:eventId", element: <EventDetailPage /> },
              { path: "members", element: <MembersPage /> },
            ],
          },
        ],
      },
      {
        path: "scanner",
        element: <ScannerLayout />,
        children: [{ index: true, element: <ScannerHomePage /> }],
      },
    ],
  },
]);

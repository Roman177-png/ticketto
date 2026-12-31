import { Suspense } from "react";
import { Navigate, createBrowserRouter } from "react-router-dom";

import { OrganizerLayout } from "@/components/layouts/organizer-layout";
import { PublicLayout } from "@/components/layouts/public-layout";
import { ProtectedRoute } from "@/app/protected-route";
import { RouteError } from "@/app/route-error";
import { ScannerHomePage, ScannerLayout } from "@/app/lazy-scanner";
import { LoginPage } from "@/features/auth/routes/login-page";
import { RegisterPage } from "@/features/auth/routes/register-page";
import { EventDetailPage as PublicEventDetailPage } from "@/features/catalog/routes/event-detail-page";
import { EventsListPage as PublicEventsListPage } from "@/features/catalog/routes/events-list-page";
import { SeatMapPage } from "@/features/seat-map/routes/seat-map-page";
import { WaitingRoomPage } from "@/features/waiting-room/routes/waiting-room-page";
import { HomePage } from "@/features/home/routes/home-page";
import { AuditLogPage } from "@/features/organizer/routes/audit-log-page";
import { EventAnalyticsPage } from "@/features/organizer/routes/event-analytics-page";
import { EventDetailPage } from "@/features/organizer/routes/event-detail-page";
import { EventSeatMapPage } from "@/features/organizer/routes/event-seat-map-page";
import { EventsListPage } from "@/features/organizer/routes/events-list-page";
import { MembersPage } from "@/features/organizer/routes/members-page";
import { OrganizationsPage } from "@/features/organizer/routes/organizations-page";
import { SettingsPage } from "@/features/organizer/routes/settings-page";
import { VenuesPage } from "@/features/organizer/routes/venues-page";
import { OrderCancelPage } from "@/features/orders/routes/order-cancel-page";
import { OrderSuccessPage } from "@/features/orders/routes/order-success-page";
import { MyTicketsPage } from "@/features/tickets/routes/my-tickets-page";
import { VenueLayoutEditorPage } from "@/features/venue-editor/routes/venue-layout-editor-page";

export const router = createBrowserRouter([
  {
    element: <PublicLayout />,
    errorElement: <RouteError />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "events", element: <PublicEventsListPage /> },
      { path: "events/:eventId", element: <PublicEventDetailPage /> },
    ],
  },
  { path: "login", element: <LoginPage />, errorElement: <RouteError /> },
  { path: "register", element: <RegisterPage />, errorElement: <RouteError /> },
  { path: "events/:eventId/seats", element: <SeatMapPage />, errorElement: <RouteError /> },
  {
    path: "events/:eventId/waiting-room",
    element: <WaitingRoomPage />,
    errorElement: <RouteError />,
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
              { path: "events/:eventId/seat-map", element: <EventSeatMapPage /> },
              { path: "events/:eventId/analytics", element: <EventAnalyticsPage /> },
              { path: "venues", element: <VenuesPage /> },
              { path: "venues/:venueId/layout", element: <VenueLayoutEditorPage /> },
              { path: "members", element: <MembersPage /> },
              { path: "audit-log", element: <AuditLogPage /> },
              { path: "settings", element: <SettingsPage /> },
            ],
          },
        ],
      },
      {
        path: "scanner",
        element: (
          <Suspense fallback={null}>
            <ScannerLayout />
          </Suspense>
        ),
        children: [
          {
            index: true,
            element: (
              <Suspense fallback={null}>
                <ScannerHomePage />
              </Suspense>
            ),
          },
        ],
      },
      {
        element: <PublicLayout />,
        children: [
          { path: "tickets", element: <MyTicketsPage /> },
          { path: "orders/:orderId/success", element: <OrderSuccessPage /> },
          { path: "orders/:orderId/cancel", element: <OrderCancelPage /> },
        ],
      },
    ],
  },
]);

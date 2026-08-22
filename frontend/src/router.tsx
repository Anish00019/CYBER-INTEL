import { createBrowserRouter, Navigate } from "react-router-dom";

import { ProtectedRoute } from "./auth/ProtectedRoute";
import { AppLayout } from "./components/layout/AppLayout";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { ComplaintDetailsPage } from "./pages/ComplaintDetailsPage";
import { ComplaintsPage } from "./pages/ComplaintsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { GraphPage } from "./pages/GraphPage";
import { InvestigationsPage } from "./pages/InvestigationsPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { NewComplaintPage } from "./pages/NewComplaintPage";
import { NotAuthorizedPage } from "./pages/NotAuthorizedPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RegisterPage } from "./pages/RegisterPage";
import { UpcomingFeaturePage } from "./pages/UpcomingFeaturePage";

export const router = createBrowserRouter([
  { path: "/", element: <LandingPage /> },
  { path: "/login", element: <LoginPage /> },
  { path: "/register", element: <RegisterPage /> },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { path: "/dashboard", element: <DashboardPage /> },
          { path: "/complaints", element: <ComplaintsPage /> },
          { path: "/complaints/:id", element: <ComplaintDetailsPage /> },
          { path: "/profile", element: <ProfilePage /> },
          { path: "/not-authorized", element: <NotAuthorizedPage /> },
        ],
      },
    ],
  },
  {
    element: <ProtectedRoute allowedRoles={["CITIZEN"]} />,
    children: [
      {
        element: <AppLayout />,
        children: [{ path: "/complaints/new", element: <NewComplaintPage /> }],
      },
    ],
  },
  {
    element: <ProtectedRoute allowedRoles={["INVESTIGATOR", "ADMIN"]} />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { path: "/investigations", element: <InvestigationsPage /> },
          { path: "/analytics", element: <AnalyticsPage /> },
          { path: "/graph", element: <GraphPage /> },
        ],
      },
    ],
  },
  {
    element: <ProtectedRoute allowedRoles={["ADMIN"]} />,
    children: [
      {
        element: <AppLayout />,
        children: [
          {
            path: "/users",
            element: (
              <UpcomingFeaturePage
                title="User management"
                step="Future admin workflow"
                description="Admin user management will be connected after complaint and investigation workflows are stable."
              />
            ),
          },
          { path: "/audit-logs", element: <AuditLogsPage /> },
        ],
      },
    ],
  },
  { path: "/home", element: <Navigate to="/" replace /> },
  { path: "*", element: <NotFoundPage /> },
]);

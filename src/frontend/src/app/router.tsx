import { createBrowserRouter, Navigate } from "react-router";
import { Spinner } from "@/components/ui";
import { FilterProvider } from "./filters";
import { Layout } from "./Layout";
import { RequireAuth } from "./RequireAuth";

/**
 * Pages are code-split: each route loads its own chunk on first visit, so the public website and
 * the sign-in page do not download the charting and analytics code.
 */
export const router = createBrowserRouter([
  { path: "/login", lazy: () => import("@/features/auth/LoginPage").then((m) => ({ Component: m.LoginPage })) },
  { path: "/welcome", lazy: () => import("@/features/site/HomePage").then((m) => ({ Component: m.HomePage })) },
  { path: "/legal/:doc", lazy: () => import("@/features/site/LegalPage").then((m) => ({ Component: m.LegalPage })) },
  {
    element: <RequireAuth><FilterProvider><Layout /></FilterProvider></RequireAuth>,
    hydrateFallbackElement: <Spinner />,
    children: [
      { index: true, lazy: () => import("@/features/dashboard/DashboardPage").then((m) => ({ Component: m.DashboardPage })) },
      { path: "transactions", lazy: () => import("@/features/transactions/TransactionsPage").then((m) => ({ Component: m.TransactionsPage })) },
      { path: "imports", lazy: () => import("@/features/imports/ImportsPage").then((m) => ({ Component: m.ImportsPage })) },
      { path: "collections", lazy: () => import("@/features/collections/CollectionsPage").then((m) => ({ Component: m.CollectionsPage })) },
      { path: "alerts", lazy: () => import("@/features/alerts/AlertsPage").then((m) => ({ Component: m.AlertsPage })) },
      { path: "simulator", lazy: () => import("@/features/simulator/SimulatorPage").then((m) => ({ Component: m.SimulatorPage })) },
      { path: "insights", lazy: () => import("@/features/insights/InsightsPage").then((m) => ({ Component: m.InsightsPage })) },
      { path: "customers", lazy: () => import("@/features/customers/CustomersPage").then((m) => ({ Component: m.CustomersPage })) },
      { path: "loyalty", lazy: () => import("@/features/loyalty/LoyaltyPage").then((m) => ({ Component: m.LoyaltyPage })) },
      { path: "profile", lazy: () => import("@/features/merchant/ProfilePage").then((m) => ({ Component: m.ProfilePage })) },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);

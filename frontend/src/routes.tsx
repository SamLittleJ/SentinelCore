import { Navigate, type RouteObject } from 'react-router'

import { AppShell } from '@/components/layout/AppShell'
import { RequireAuth, RequireOrganizationAccess, RequireOwner } from '@/features/auth/guards'
import { INVITE_PATH, RESET_PASSWORD_PATH } from '@/features/auth/invitation-link'
import { AcceptInvitationPage } from '@/pages/AcceptInvitationPage'
import { LoginPage } from '@/pages/LoginPage'
import { MyActivityPage } from '@/pages/MyActivityPage'
import { MyOverviewPage } from '@/pages/MyOverviewPage'
import { MySessionsPage } from '@/pages/MySessionsPage'
import { ResetPasswordPage } from '@/pages/ResetPasswordPage'
import { NotFoundPage } from '@/pages/SimplePages'
import {
  OrgApiKeysPage,
  OrgAuditPage,
  OrgEventsPage,
  OrgOrganizationsPage,
  OrgOverviewPage,
  OrgUserPage,
  OrgUsersPage,
} from '@/pages/lazy'

// Shared by the browser router (main.tsx) and the memory router in tests.
export const appRoutes: RouteObject[] = [
  { path: '/login', element: <LoginPage /> },
  { path: INVITE_PATH, element: <AcceptInvitationPage /> },
  { path: RESET_PASSWORD_PATH, element: <ResetPasswordPage /> },
  {
    element: <RequireAuth />,
    children: [
      {
        element: <AppShell />,
        children: [
          { index: true, element: <Navigate to="/me" replace /> },
          { path: 'me', element: <MyOverviewPage /> },
          { path: 'me/sessions', element: <MySessionsPage /> },
          { path: 'me/activity', element: <MyActivityPage /> },
          {
            path: 'org',
            element: <RequireOrganizationAccess />,
            children: [
              { index: true, element: <OrgOverviewPage /> },
              { path: 'events', element: <OrgEventsPage /> },
              { path: 'audit', element: <OrgAuditPage /> },
              { path: 'users', element: <OrgUsersPage /> },
              { path: 'users/:userId', element: <OrgUserPage /> },
              { path: 'api-keys', element: <OrgApiKeysPage /> },
              {
                element: <RequireOwner />,
                children: [{ path: 'organizations', element: <OrgOrganizationsPage /> }],
              },
            ],
          },
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  },
]

import { createRouter, createWebHistory } from 'vue-router'
import { ensureAdminAccess, ensureSessionData, roleLanding, session } from '@/data/session'

const businessDevTabs = [
  { label: 'Records & Metrics', to: '/business-dev/overview' },
  { label: 'Pipeline', to: '/business-dev/pipeline' },
  { label: 'Deals', to: '/business-dev/deals' },
  { label: 'Stages', to: '/business-dev/stages' },
  { label: 'Clients', to: '/business-dev/clients' },
  { label: 'Products', to: '/business-dev/products' },
  { label: 'Contracts', to: '/business-dev/contracts' },
]

const financeTabs = [
  { label: 'Records & Metrics', to: '/finance/overview' },
  { label: 'Invoices', to: '/finance/invoices' },
  { label: 'Client Payments', to: '/finance/payments' },
  { label: 'Expenses', to: '/finance/expenses' },
]

const operationsTabs = [
  { label: 'Records & Metrics', to: '/operations/overview' },
  { label: 'Projects', to: '/operations/projects' },
  { label: 'Deployments', to: '/operations/deployments' },
  { label: 'Tools', to: '/operations/tools' },
  { label: 'Engagement Logs', to: '/operations/engagements' },
]

const routes = [
  {
    path: '/',
    redirect: '/dashboard',
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/pages/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/pages/Dashboard.vue'),
  },
  {
    path: '/business-dev',
    component: () => import('@/layouts/DepartmentLayout.vue'),
    props: { tabs: businessDevTabs },
    meta: { module: 'business_dev' },
    children: [
      { path: '', redirect: '/business-dev/overview' },
      {
        path: 'overview',
        name: 'BusinessDevOverview',
        component: () => import('@/pages/business-dev/BusinessDevDashboard.vue'),
      },
      {
        path: 'pipeline',
        name: 'Pipeline',
        component: () => import('@/pages/business-dev/Pipeline.vue'),
      },
      {
        path: 'deals',
        name: 'Deals',
        component: () => import('@/pages/business-dev/Deals.vue'),
      },
      {
        path: 'stages',
        name: 'Stages',
        component: () => import('@/pages/business-dev/Stages.vue'),
      },
      {
        path: 'clients',
        name: 'Clients',
        component: () => import('@/pages/business-dev/Clients.vue'),
      },
      {
        path: 'products',
        name: 'Products',
        component: () => import('@/pages/business-dev/Products.vue'),
      },
      {
        path: 'contracts',
        name: 'Contracts',
        component: () => import('@/pages/business-dev/Contracts.vue'),
      },
    ],
  },
  {
    path: '/admin/users',
    name: 'AdminUsers',
    component: () => import('@/pages/admin/AdminUsers.vue'),
    meta: { requiresAdmin: true },
  },
  {
    path: '/operations',
    component: () => import('@/layouts/DepartmentLayout.vue'),
    props: { tabs: operationsTabs },
    meta: { module: 'operations' },
    children: [
      { path: '', redirect: '/operations/overview' },
      {
        path: 'overview',
        name: 'OperationsOverview',
        component: () => import('@/pages/operations/OperationsOverview.vue'),
      },
      {
        path: 'projects',
        name: 'OperationsProjects',
        component: () => import('@/pages/operations/OperationsRecords.vue'),
        props: {
          title: 'Projects',
          doctype: 'Project',
          kind: 'Project',
          orderBy: 'modified desc',
          columns: [
            { key: 'name', label: 'ID' },
            { key: 'project_name', label: 'Project' },
            { key: 'client', label: 'Client' },
            { key: 'contract', label: 'Contract' },
            { key: 'stage', label: 'Status', type: 'status' },
            { key: 'start_date', label: 'Start' },
            { key: 'committed_date', label: 'Planned due' },
            { key: 'actual_delivery_date', label: 'End' },
          ],
        },
      },
      {
        path: 'deployments',
        name: 'OperationsDeployments',
        component: () => import('@/pages/operations/OperationsRecords.vue'),
        props: {
          title: 'Deployments',
          doctype: 'Deployment',
          kind: 'Deployment',
          orderBy: 'modified desc',
          columns: [
            { key: 'name', label: 'Deployment' },
            { key: 'application_name', label: 'Application' },
            { key: 'project', label: 'Project' },
            { key: 'hosting_platform', label: 'Platform' },
            { key: 'url', label: 'URL' },
            { key: 'status', label: 'Status', type: 'status' },
            { key: 'deployment_details', label: 'Details' },
            { key: 'last_deployed', label: 'Last deployed', type: 'datetime' },
            { key: 'last_checked', label: 'Last checked', type: 'datetime' },
          ],
        },
      },
      {
        path: 'tools',
        name: 'OperationsTools',
        component: () => import('@/pages/operations/OperationsRecords.vue'),
        props: {
          title: 'Tools',
          doctype: 'Tool Subscription',
          kind: 'Tool',
          orderBy: 'renewal_date asc',
          columns: [
            { key: 'tool_name', label: 'Tool' },
            { key: 'billing_cycle', label: 'Billing' },
            { key: 'current_cost', label: 'Cost', type: 'money' },
            { key: 'renewal_date', label: 'Renewal' },
          ],
        },
      },
      {
        path: 'engagements',
        name: 'OperationsEngagements',
        component: () => import('@/pages/operations/OperationsRecords.vue'),
        props: {
          title: 'Engagement Logs',
          doctype: 'Client Engagement Log',
          kind: 'Engagement',
          orderBy: 'contact_date desc',
          columns: [
            { key: 'client', label: 'Client' },
            { key: 'contact_date', label: 'Date' },
            { key: 'channel', label: 'Channel', type: 'status' },
            { key: 'notes', label: 'Notes' },
          ],
        },
      },
    ],
  },
  {
    path: '/finance',
    component: () => import('@/layouts/DepartmentLayout.vue'),
    props: () => ({
      tabs: financeTabs.filter((tab) => tab.to !== '/finance/payments' || session.isCFO),
    }),
    meta: { module: 'finance' },
    children: [
      { path: '', redirect: '/finance/overview' },
      {
        path: 'overview',
        name: 'FinanceOverview',
        component: () => import('@/pages/finance/FinanceOverview.vue'),
      },
      {
        path: 'invoices',
        name: 'FinanceInvoices',
        component: () => import('@/pages/finance/FinanceList.vue'),
        props: {
          title: 'Invoices',
          doctype: 'Invoice',
          createKind: 'Invoice',
          orderBy: 'issue_date desc',
          columns: [
            { key: 'name', label: 'ID' },
            { key: 'client', label: 'Client' },
            { key: 'amount', label: 'Amount', type: 'money' },
            { key: 'paid_amount', label: 'Paid', type: 'money' },
            { key: 'outstanding_amount', label: 'Outstanding', type: 'money' },
            { key: 'issue_date', label: 'Issued' },
            { key: 'due_date', label: 'Due' },
            { key: 'status', label: 'Status' },
            { key: 'owner', label: 'Entered by' },
          ],
        },
      },
      {
        path: 'payments',
        name: 'FinancePayments',
        component: () => import('@/pages/finance/ClientPayments.vue'),
        meta: { requiresCFO: true },
      },
      {
        path: 'expenses',
        name: 'FinanceExpenses',
        component: () => import('@/pages/finance/FinanceList.vue'),
        props: {
          title: 'Expenses',
          doctype: 'Expense',
          createKind: 'Expense',
          orderBy: 'expense_date desc',
          columns: [
            { key: 'category', label: 'Category' },
            { key: 'amount', label: 'Amount', type: 'money' },
            { key: 'expense_date', label: 'Date' },
            { key: 'project', label: 'Project' },
            { key: 'owner', label: 'Entered by' },
          ],
        },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
]

let router = createRouter({
  history: createWebHistory('/frontend'),
  routes,
})

export default router

router.beforeEach(async (to) => {
  if (to.meta.public) {
    if (session.isLoggedIn) {
      await ensureSessionData()
      return roleLanding()
    }
    return true
  }
  await ensureSessionData()
  if (!session.isLoggedIn || session.user === 'Guest') {
    return { name: 'Login', query: to.fullPath === '/' ? {} : { redirect: to.fullPath } }
  }
  if (to.meta.requiresAdmin && !(await ensureAdminAccess())) {
    return { path: '/dashboard' }
  }
  if (to.meta.requiresCFO && !session.isCFO) {
    return { path: '/dashboard' }
  }
  const module = to.meta.module as string | undefined
  if (module && !session.canRead(module)) {
    return { path: '/dashboard' }
  }
})

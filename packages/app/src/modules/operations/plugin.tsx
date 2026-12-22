import { createFrontendPlugin, PageBlueprint } from '@backstage/frontend-plugin-api';
import DashboardIcon from '@material-ui/icons/Dashboard';

const operationsPage = PageBlueprint.make({
  params: {
    path: '/operations',
    title: 'Operations',
    icon: <DashboardIcon />,
    loader: () => import('./OperationsPage').then(m => <m.OperationsPage />),
  },
});

// Native extension, deliberately outside the customer-facing application.
export const operationsPlugin = createFrontendPlugin({
  pluginId: 'golfdb-operations',
  extensions: [operationsPage],
});

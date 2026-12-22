import { createFrontendPlugin, createRouteRef, PageBlueprint } from '@backstage/frontend-plugin-api';
import AccountTreeIcon from '@material-ui/icons/AccountTree';
const routeRef = createRouteRef();
const page = PageBlueprint.make({
  params: { path: '/framework-map', title: 'Framework Map', icon: <AccountTreeIcon />, routeRef,
    loader: () => import('./Page').then(m => <m.FrameworkMapPage />) },
});
export const frameworkMapPlugin = createFrontendPlugin({
  pluginId: 'framework-map', routes: { root: routeRef }, extensions: [page],
});

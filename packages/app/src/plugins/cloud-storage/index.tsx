import { createFrontendPlugin, createRouteRef, PageBlueprint } from '@backstage/frontend-plugin-api';
import CloudUploadIcon from '@material-ui/icons/CloudUpload';
const routeRef = createRouteRef();
const page = PageBlueprint.make({
  params: { path: '/cloud-storage', title: 'Cloud Storage', icon: <CloudUploadIcon />, routeRef,
    loader: () => import('./Page').then(m => <m.CloudStoragePage />) },
});
export const cloudStoragePlugin = createFrontendPlugin({
  pluginId: 'cloud-storage', routes: { root: routeRef }, extensions: [page],
});

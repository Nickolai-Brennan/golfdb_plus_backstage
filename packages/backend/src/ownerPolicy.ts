// The only human identity currently registered in this solo-founder portal.
// Add users only through a reviewed catalog and policy change.
import { createBackendModule } from '@backstage/backend-plugin-api';
import { AuthorizeResult, PolicyDecision } from '@backstage/plugin-permission-common';
import { PermissionPolicy, PolicyQuery, PolicyQueryUser } from '@backstage/plugin-permission-node';
import { policyExtensionPoint } from '@backstage/plugin-permission-node/alpha';

export const OWNER = 'user:default/nickolai-brennan';
export class OwnerPolicy implements PermissionPolicy {
  async handle(_request: PolicyQuery, user?: PolicyQueryUser): Promise<PolicyDecision> {
    // The permission service authenticates the caller before invoking this policy.
    return { result: user?.info.userEntityRef === OWNER ? AuthorizeResult.ALLOW : AuthorizeResult.DENY };
  }
}

export const ownerPolicyModule = createBackendModule({
  pluginId: 'permission',
  moduleId: 'golfdb-owner-policy',
  register({ registerInit }) {
    registerInit({
      deps: { policy: policyExtensionPoint },
      async init({ policy }) { policy.setPolicy(new OwnerPolicy()); },
    });
  },
});

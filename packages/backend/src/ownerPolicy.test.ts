import { AuthorizeResult } from '@backstage/plugin-permission-common';
import { PolicyQuery, PolicyQueryUser } from '@backstage/plugin-permission-node';
import { OWNER, OwnerPolicy } from './ownerPolicy';

const query: PolicyQuery = { permission: { name: 'catalog.entity.read', type: 'resource', resourceType: 'catalog-entity', attributes: { action: 'read' } } };
const identity = (userEntityRef: string): PolicyQueryUser => ({
  credentials: { $$type: '@backstage/BackstageCredentials', principal: { type: 'user', userEntityRef } },
  info: { userEntityRef, ownershipEntityRefs: [userEntityRef] },
});
describe('owner permission policy', () => {
  it('allows the registered owner', async () => {
    expect(await new OwnerPolicy().handle(query, identity(OWNER))).toEqual({ result: AuthorizeResult.ALLOW });
  });
  it('denies missing and other identities, even those with a similar name', async () => {
    const policy = new OwnerPolicy();
    for (const user of [undefined, identity('user:default/guest'), identity('user:other/nickolai-brennan')]) {
      expect(await policy.handle(query, user)).toEqual({ result: AuthorizeResult.DENY });
    }
  });
});

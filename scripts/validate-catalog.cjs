// Validate the operator-maintained manifest and referenced contract before deployment.
const fs = require('node:fs');
const yaml = require('js-yaml');
const model = require('@backstage/catalog-model');

async function main() {
  const entities = yaml.loadAll(fs.readFileSync('catalog-info.yaml', 'utf8'));
  const validators = {
    Component: model.componentEntityV1alpha1Validator,
    API: model.apiEntityV1alpha1Validator,
    Resource: model.resourceEntityV1alpha1Validator,
    Group: model.groupEntityV1alpha1Validator,
    User: model.userEntityV1alpha1Validator,
    System: model.systemEntityV1alpha1Validator,
  };
  const refs = new Set(entities.map(e => model.stringifyEntityRef(e)));
  if (refs.size !== entities.length) throw new Error('Duplicate catalog entity references');
  const verify = (ref, kind) => {
    const canonical = model.stringifyEntityRef(model.parseEntityRef(ref, { defaultKind: kind, defaultNamespace: 'default' }));
    if (!refs.has(canonical)) throw new Error(`Unresolved catalog reference: ${canonical}`);
  };
  for (const entity of entities) {
    if (entity.kind === 'API') {
      const text = entity.spec.definition.$text;
      if (text !== './catalog/fastapi-openapi.json') throw new Error('Unexpected API contract path');
      entity.spec.definition = fs.readFileSync(text, 'utf8');
      const contract = JSON.parse(entity.spec.definition);
      if (!contract.openapi || !contract.paths['/health'] || !contract.paths['/api/v1/data-ops/readiness']) throw new Error('API contract missing expected paths');
    }
    if (!validators[entity.kind] || !await validators[entity.kind].check(entity)) throw new Error(`Invalid entity: ${entity.metadata.name}`);
    const spec = entity.spec;
    if (spec.owner) verify(spec.owner, 'Group');
    if (spec.system) verify(spec.system, 'System');
    for (const dep of spec.dependsOn || []) verify(dep, 'Component');
    for (const api of [...(spec.providesApis || []), ...(spec.consumesApis || [])]) verify(api, 'API');
    for (const group of spec.memberOf || []) verify(group, 'Group');
  }
  const owners = entities.filter(e => e.kind === 'User');
  if (owners.length !== 1 || owners[0].metadata.name !== 'nickolai-brennan' || owners[0].metadata.annotations['github.com/user-id'] !== 'U_kgDOBaCy2Q') {
    throw new Error('Owner identity registry changed; review OAuth and policy together');
  }
  console.log(`PASS: ${entities.length} catalog entities, relationships and OpenAPI contract`);
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });

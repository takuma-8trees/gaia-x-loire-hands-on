const test = require('node:test');
const assert = require('node:assert/strict');
const server = require('./server.cjs');
test('only the synthetic fixture is accepted; other identifiers and methods fail', async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    const base = `http://127.0.0.1:${server.address().port}`;
    const path = '/api/v1/lei-records/00000000000000000000';
    const ok = await fetch(base + path);
    assert.equal(ok.status, 200);
    const body = await ok.json();
    assert.equal(body.data.attributes.lei, '00000000000000000000');
    assert.equal(body.data.attributes.entity.headquartersAddress.country, 'FR');
    assert.equal(body.meta.labOnly, true);
    assert.equal((await fetch(base + '/api/v1/lei-records/11111111111111111111')).status, 404);
    assert.equal((await fetch(base + path, { method: 'POST' })).status, 404);
    assert.equal((await fetch(base + '/')).status, 404);
  } finally {
    await new Promise(resolve => server.close(resolve));
  }
});

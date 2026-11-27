// Local test fixture only. No external requests or real legal entities.
const http = require('node:http');
const LEI = '00000000000000000000'; // Deliberately not a valid issued LEI.
const server = http.createServer((req, res) => {
  res.setHeader('Content-Type', 'application/vnd.api+json');
  res.setHeader('Cache-Control', 'no-store');
  if (req.method === 'GET' && req.url === `/api/v1/lei-records/${LEI}`) {
    res.writeHead(200);
    res.end(JSON.stringify({ data: { type: 'lei-records', id: LEI, attributes: {
      lei: LEI, entity: { legalName: { name: 'Example Lab Organization (fictional)' },
        headquartersAddress: { country: 'FR', region: 'FR-59' },
        legalAddress: { country: 'FR', region: 'FR-59' } }
    } }, meta: { labOnly: true, description: 'Synthetic fixture; not a GLEIF record' } }));
  } else {
    res.writeHead(404);
    res.end(JSON.stringify({ errors: [{ title: 'Unknown lab test identifier' }] }));
  }
  console.log(`${req.method} ${req.url} ${res.statusCode}`);
});
module.exports = server;
if (require.main === module) {
  server.listen(8080, '0.0.0.0', () => console.log('LEI mock: local synthetic fixture only'));
}

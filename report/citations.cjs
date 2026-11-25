// Procesorul CSL folosit și de Zotero; rezultatele rămân în câmpuri Word ADDIN.
const fs = require('node:fs');
const CSL = require('/workspace/.getfit-build/report-csl/node_modules/citeproc');
const dir = '/workspace/artifacts/GetFit-raport';
const items = JSON.parse(fs.readFileSync('/workspace/Year-Project/report/sources.json', 'utf8'));
const clusters = JSON.parse(fs.readFileSync(dir + '/citation-clusters.json', 'utf8'));
const byID = Object.fromEntries(items.map(x => [x.id, x]));
const style = fs.readFileSync(dir + '/evidence/ieee.csl', 'utf8');
const locale = fs.readFileSync(dir + '/evidence/sources/locale-en-US.txt', 'utf8');
const engine = new CSL.Engine({retrieveLocale: () => locale, retrieveItem: id => byID[id]}, style, 'en-US');
engine.setOutputFormat('html');
const prior = [], results = {};
for (const c of clusters) {
  const citation = {citationID:c.id, citationItems:c.items.map(id => ({id})), properties:{noteIndex:0}};
  const changes = engine.processCitationCluster(citation, prior, [])[1];
  for (const [index, value] of changes) results[clusters[index].id] = value;
  prior.push([citation.citationID, 0]);
}
const [params, entries] = engine.makeBibliography();
fs.writeFileSync(dir + '/bibliography-rendered.json', JSON.stringify({citations:results, params, entries, processor:'citeproc-js 2.4.63; CSL IEEE', sources:items}, null, 2));
console.log('CSL IEEE:', clusters.length, 'citări,', entries.length, 'surse');

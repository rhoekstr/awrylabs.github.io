// Puts Lumi's own map on lumi.html, from the game's files. The ground goes into assets/lumi/map.svg, and the places, which are links, into the page.
// Run it when a new place is live:
//
//     node scripts/generate-lumi-map.mjs ../Lumi
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const game = resolve(process.argv[2], 'web/map');
const site = resolve(import.meta.dirname, '..');
const { P, svg } = await import(`${game}/map.js`);
const { LAND } = await import(`${game}/land.js`);
const text = /<text[^]*?<\/text>/g;

const whole = svg('', P.map(p => p[0]), []);
const start = whole.indexOf('<g class="pl"');
const ground = whole.slice(whole.indexOf('</defs>') + 7, start);
const frame = whole.match(/<clipPath id="fr">.*?<\/clipPath>/)[0];
// The coastline is drawn several times, so it is written down once. A picture cannot use the page's lettering, so the words go into the page.
writeFileSync(`${site}/assets/lumi/map.svg`,
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -62 1200 712"><defs>${frame}<path id="land" d="${LAND}"/></defs>${ground.replaceAll(`<path d="${LAND}"`, '<use href="#land"').replace(text, '')}</svg>\n`);

const inside = whole.slice(start, whole.lastIndexOf('</svg>')).split('<g class="pl"').slice(1);
const places = P.map(([id, name, where, , , , , lit, passing], i) => {
  const move = inside[i].match(/transform="(translate\([^)]*\))"/)[1];
  const picture = inside[i].slice(inside[i].indexOf('>') + 1, inside[i].lastIndexOf('</g>')).replaceAll('url(#r)', 'url(#lu-r)').replaceAll('url(#n)', 'url(#lu-n)');
  return `<a class="lu-place" href="https://lumi.awrylabs.com/?place=${id}" target="_blank" rel="noopener" aria-label="${name}, ${where}" data-lit="${lit}" data-passing="${passing}" transform="${move}">${picture}</a>`;
});
const [north, title] = ground.match(text);
const defs = whole.match(/<defs>[^]*?<\/defs>/)[0].replace(frame, '').replace('id="r"', 'id="lu-r"').replace('id="n"', 'id="lu-n"');
const fill = (page, name, words) => {
  const marks = new RegExp(`<!-- ${name} -->[^]*<!-- /${name} -->`);
  if (!marks.test(page)) throw Error(`lumi.html needs <!-- ${name} --> and <!-- /${name} -->`);
  return page.replace(marks, () => `<!-- ${name} -->${words}<!-- /${name} -->`);
};
const list = P.map(([id, name, where]) => `<li><a href="https://lumi.awrylabs.com/?place=${id}" target="_blank" rel="noopener">${name}, ${where}</a></li>`);
let page = readFileSync(`${site}/lumi.html`, 'utf8');
page = fill(page, 'places', `${defs}<g class="lu-words" aria-hidden="true"><g transform="translate(112 470)">${north}</g>${title}</g>\n${places.join('\n')}`);
page = fill(page, 'list', list.join('\n'));
writeFileSync(`${site}/lumi.html`, page);
console.log(`  ${places.length} places`);

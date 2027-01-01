// Montre un stade dans le vrai client du jeu : ouverture puis vue de jeu.
// node tools/stadium_review/jeu.mjs <STADE> <dossier d'un modèle à l'essai, ou -> <préfixe des images> [durée en s] [port] [intervalle en ms]
// Durée « jeu » : sans l'ouverture, une image de la vue de match et la cadence mesurée.
// Le serveur : python3 -m tools.browser_benchmark --port 9927 --cast mixed
import {chromium} from '../../tools/website/node_modules/playwright/index.mjs';
import {readFileSync, existsSync} from 'node:fs';
import {basename, dirname} from 'node:path';
const [stade, modele, prefixe, duree = '14', port = '9927', intervalle = '1500'] = process.argv.slice(2);
const racine = dirname(dirname(dirname(new URL(import.meta.url).pathname)));
const chemin = JSON.parse(readFileSync(`${racine}/resources/stadiums.json`)).stadiums[stade].path;
const navigateur = await chromium.launch({headless: true, args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required', '--enable-unsafe-swiftshader', '--use-angle=swiftshader']});
const page = await navigateur.newPage({viewport: duree === 'jeu' && process.env.PETIT ? {width: 512, height: 300} : {width: 1024, height: 600}});
const servis = new Set(), soucis = [];
page.on('pageerror', (e) => soucis.push(e.message.slice(0, 200)));
page.on('response', (r) => { if (r.status() >= 400) soucis.push(`${r.status()} ${r.url().slice(-80)}`); });
page.on('console', (m) => { if (/error|Error|exception/.test(m.text())) soucis.push(m.text().slice(0, 220)); });
await page.route('**/benchmark-fixture.json', (r) => r.fulfill({path: `${racine}/.local/stades/travail/fixtures/${stade}${duree === 'jeu' ? '-jeu' : ''}.json`, contentType: 'application/json'}));
if (modele !== '-') await page.route(`**/${dirname(chemin)}/**`, (r) => {
  const nom = decodeURIComponent(new URL(r.request().url()).pathname);
  const fichier = nom.endsWith('.dae') ? `${modele}/model.dae` : `${modele}/images/${basename(nom)}`;
  if (!existsSync(fichier)) { soucis.push(`absent ${fichier}`); return r.fulfill({status: 404}); }
  servis.add(basename(fichier));
  return r.fulfill({path: fichier});
});
const attends = async (f, quoi, ms = 45000) => { const fin = Date.now() + ms; while (Date.now() < fin) { try { if (await f()) return; } catch {} await page.waitForTimeout(100); } throw new Error(`délai : ${quoi}`); };
const api = (...a) => page.evaluate((a) => window.benchmarkAPI(...a), a);
try {
  await page.goto(`http://127.0.0.1:${port}/benchmark-runner.html?fps=60&option=${encodeURIComponent(JSON.stringify({client: '/benchmark-client.swf'}))}`);
  await attends(async () => (await api('benchmarkState')).views.some((v) => /Creation|Matchmaking|Welcome/.test(v)), 'accueil');
  await api('benchmarkStart');
  await attends(async () => (await api('benchmarkState')).views.some((v) => /FieldView/.test(v)), 'terrain');
  await page.waitForTimeout(800);
  await api('benchmarkResolve');
  await attends(async () => (await api('benchmarkState')).actors == 10, 'joueurs');
  if (process.env.SANS_DISCUSSION) await api('benchmarkTune', 'ChatView', 'hide');
  if (duree === 'jeu') {
    await page.waitForTimeout(3500);
    await page.screenshot({path: `${prefixe}-jeu.png`});
    await api('benchmarkSample', 'start');
    await page.waitForTimeout(9000);
    const {samples} = await api('benchmarkSample', 'stop');
    console.log(stade, samples.length, 'images,', Math.round(samples.reduce((a, b) => a + b, 0) / samples.length), 'ms par image en moyenne');
  }
  if (duree === 'jeu') {
    // Fin de la résolution : le client l'annonce, puis rouvre le terrain pour le tour suivant.
    await api('benchmarkFinish');
    const annonces = () => page.evaluate(() => window.benchmarkNotices.map((n) => n.text));
    await attends(async () => (await annonces()).some((t) => t.includes('Outgoing ResolutionDoneMessage')), 'fin de la résolution', 150000);
    await attends(async () => (await annonces()).filter((t) => t.startsWith('Incoming FIELD_STATE')).length === 2, 'tour suivant');
    console.log(stade, 'résolution terminée, tour suivant ouvert');
  }
  const debut = Date.now();
  for (let i = 0; duree !== 'jeu' && Date.now() - debut < +duree * 1000; i++) {
    await page.screenshot({path: `${prefixe}-${String(i).padStart(2, '0')}.png`});
    console.log(i, Date.now() - debut, 'ms');
    await page.waitForTimeout(Math.max(0, (i + 1) * +intervalle - (Date.now() - debut)));
  }
} catch (e) { console.log('ÉCHEC', e.message.slice(0, 200)); await page.screenshot({path: `${prefixe}-echec.png`}); }
console.log('servis', servis.size, [...servis].join(' '), '| soucis', soucis.length, [...new Set(soucis)].slice(0, 6));
await navigateur.close();

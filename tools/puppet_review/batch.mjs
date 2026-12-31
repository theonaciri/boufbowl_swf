import { chromium } from "../website/node_modules/playwright/index.mjs";
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { resolve } from "node:path";
import { inflateSync } from "node:zlib";
const root = resolve(import.meta.dir, "../..");
const meta = JSON.parse(readFileSync(root + "/resources/fan_puppets.json"));
const controls = JSON.parse(
  readFileSync(resolve(import.meta.dir, "controls.json")),
);
if (!process.env.GRID) Object.assign(meta, controls);
const tasks = process.argv.slice(2).map(Number);
if (!tasks.length) tasks.push(...Object.keys(meta).map(Number));
const browser = await chromium.launch({
  headless: true,
  args: [
    "--no-sandbox",
    "--enable-webgl",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
    "--num-raster-threads=1",
  ],
});
async function open(cls) {
  const seen = new Set();
  const p = await browser.newPage({ viewport: { width: 1024, height: 700 } });
  p.on("console", (m) => {
    if (/Error|error/.test(m.text()))
      console.log(cls, m.text().slice(0, 250));
  });
  await p.route("**/*", async (r) => {
    const u = new URL(r.request().url()),
      k = u.pathname;
    if (u.origin !== "http://localhost") return r.abort();
    if (k == "/capture.html")
      return r.fulfill({
        contentType: "text/html",
        body: '<!doctype html><script src="/vendor/ruffle/ruffle.js"></script><div id="mount"></div>',
      });
    const skin = Number(k.match(/\/skins\/(\d+)\.swl$/)?.[1]);
    let path = resolve("../..", "." + k);
    if (k === "/bin/site-puppets.swf") path = "crew.swf";
    if (!existsSync(path)) {
      console.log("missing", k);
      return r.abort();
    }
    if (meta[skin]) seen.add(skin);
    await r.fulfill({
      path,
      ...(k.endsWith(".wasm") ? { contentType: "application/wasm" } : {}),
    });
  });
  await p.goto("http://localhost/capture.html");
  await p.evaluate(async () => {
    const p = window.RufflePlayer.newest().createPlayer();
    p.style.cssText = "width:96px;height:72px";
    document.querySelector("#mount").append(p);
    window.call = (...args) => p.ruffle().callExternalInterface(...args);
    await p.load({
      url: "/bin/site-puppets.swf",
      autoplay: "on",
      allowScriptAccess: true,
      unmuteOverlay: "hidden",
      parameters: { lang: "fr", server: "0", mock: "0", tuto: "0" },
    });
  });
  return {
    p,
    cls,
    loaded: (id) => seen.has(id),
    call: (...args) => p.evaluate((a) => call(...a), args),
  };
}
const delay = (ms) => new Promise((r) => setTimeout(r, ms));
async function start({ p, cls, call }, key) {
  let [anim, d] = key.split("_");
  for (let n = 0; n < 200; n++) {
    let s = await call(
      "puppetCreate",
      cls,
      meta[cls].gender,
      anim,
      parseInt(meta[cls].hair, 16),
      parseInt(meta[cls].skin, 16),
      parseInt(meta[cls].eyes, 16),
      +d,
    );
    if (s === "READY") break;
    if (n % 40 == 0) console.log("init", cls, s);
    if (n == 199 || String(s).startsWith("ERROR")) throw Error(s);
    await delay(100);
  }
  let status;
  for (let n = 0; n < 180; n++) {
    await delay(80);
    status = String(await call("puppetStatus"));
    if (status.split("|")[0] == key) break;
    if (n == 10)
      console.log(
        "waiting",
        cls,
        key,
        status,
        await call("direction", +d, anim),
      );
    if (n == 179) throw Error(key + " " + status);
  }
  await delay(180);
  let frames = Number(status.split("|")[2]);
  if (!frames || frames > 600) throw Error(status);
  return frames;
}
async function grid() {
  const actor = await open(0);
  const { call, p } = actor;
  const ids = [11, 61, ...Object.keys(meta).map(Number)];
  let ready;
  for (let i = 0; i < 400; i++) {
    ready = await call("crewAdd", 11, 1, 0xf5e78c, 0xeccb8e, 0x7c8335);
    if (ready === "OK") break;
    await delay(110);
  }
  if (ready !== "OK") throw Error("Missing callback: " + ready);
  for (const id of ids.slice(1)) {
    const item = meta[id] || controls[id];
    if (
      (await call(
        "crewAdd",
        id,
        item.gender,
        parseInt(item.hair, 16),
        parseInt(item.skin, 16),
        parseInt(item.eyes, 16),
      )) !== "OK"
    )
      throw Error(id);
  }
  for (let n = 0; n < 400; n++) {
    if (
      (await call("crewStatus", "AnimStatique_3")) === "2" &&
      ids.slice(2).every(actor.loaded)
    )
      break;
    if (n % 40 === 0)
      console.log(
        "init",
        await call("crewStatus", "AnimStatique_3"),
        ids.slice(2).filter((i) => !actor.loaded(i)),
      );
    if (n === 399) throw Error("loading crew");
    await delay(150);
  }
  await delay(400);
  mkdirSync("grid", { recursive: true });
  writeFileSync("grid/ids.json", JSON.stringify(ids));
  const only = process.env.KEYS?.split(",");
  const clips = JSON.parse(
    readFileSync(resolve(import.meta.dir, "directions.json")),
  ).filter(
    ([k]) =>
      only
        ? only.includes(k)
        : process.env.GRID === "all" ||
          k.endsWith("_3") ||
          k === "AnimStatiqueDos_1",
  );
  const shard = Number(process.env.SHARD ?? 0),
    count = Number(process.env.SHARDS ?? 1);
  if (
    !Number.isInteger(count) ||
    !Number.isInteger(shard) ||
    shard < 0 ||
    shard >= count
  )
    throw Error("invalid partition");
  for (const [j, [key, n, params]] of clips.entries()) {
    if (j % count !== shard) continue;
    const path = "grid/" + key;
    if (existsSync(path + "/ok")) continue;
    mkdirSync(path, { recursive: true });
    const [anim, d] = key.split("_");
    if ((await call("crewSet", anim, +d, ...params)) !== "OK")
      throw Error("crewSet");
    let status;
    for (let j = 0; j < 90; j++) {
      await delay(60);
      status = await call("crewStatus", key);
      if (Number(status) === n) break;
    }
    if (+status !== n) throw Error(key + " " + status);
    for (let i = 1; i <= n; i++) {
      const data = await p.evaluate(async ([frame, players]) => {
        if (+call("crewFrame", frame) !== players) throw Error("frame " + frame);
        await new Promise((r) =>
          requestAnimationFrame(() => requestAnimationFrame(r)),
        );
        return call("crewPixels", 0, 0, 1);
      }, [i, ids.length]);
      if (!data || data.startsWith("ERROR")) throw Error(String(data));
      const z = Buffer.from(data, "base64");
      if (inflateSync(z).length !== 1120 * Math.ceil(ids.length / 7) * 180 * 4) throw Error("size");
      writeFileSync(path + "/" + i + ".z", z);
    }
    writeFileSync(path + "/ok", String(n));
    console.log("Done", key, n);
  }
}
try {
  if (process.env.GRID) await grid();
  else {
    const actor = await open(0);
    for (const id of tasks) {
      actor.cls = id;
      const path = "poses/" + id;
      mkdirSync(path, { recursive: true });
      // Other poses to look at closely, such as POSES=AnimStatique_2,AnimStatique_4.
      for (const key of [
        "AnimStatiqueSansCercle_3",
        ...(process.env.POSES?.split(",") ?? []),
      ]) {
        const sheet =
          key === "AnimStatiqueSansCercle_3" && id < 500 && ![91, 92, 141].includes(id);
        if (
          existsSync(path + "/" + key + ".z") &&
          (!sheet || existsSync(path + "/sheet.z"))
        )
          continue;
        const n = await start(actor, key);
        if (!actor.loaded(id)) throw Error("Skin absent " + id);
        const frame = key.startsWith("AnimStatique") ? 1 : Math.round(n * 0.4);
        const data = await actor.p.evaluate(
          async ({ frame, key }) => {
            const f = call("puppetFrame", frame);
            await new Promise((r) =>
              requestAnimationFrame(() => requestAnimationFrame(r)),
            );
            const bounds = call("puppetMeasure", true)
              .match(/-?\d+(?:\.\d+)?/g)
              .map(Number);
            const [x, y, w, h] = bounds;
            const scale = Math.min(388 / w, 454 / h);
            return {
              f,
              bounds,
              png: call("puppetPNG", x + w / 2, y + h / 2, scale),
            };
          },
          { frame, key },
        );
        if (+data.f !== frame) throw Error(key + " frame " + data.f);
        const z = Buffer.from(data.png, "base64");
        if (inflateSync(z).length !== 420 * 480 * 4) throw Error(key);
        writeFileSync(path + "/" + key + ".z", z);
        console.log("OK", id, key, n, data.bounds);
        if (sheet) {
          const posed = await actor.p.evaluate((bounds) => {
            if (+call("sheetPose") !== 5) throw Error("Missing joints");
            const [x, y, w, h] = bounds;
            return call(
              "puppetPNG",
              x + w / 2,
              y + h / 2,
              Math.min(388 / w, 454 / h),
            );
          }, data.bounds);
          const b = Buffer.from(posed, "base64");
          if (inflateSync(b).length !== 420 * 480 * 4) throw Error(key);
          writeFileSync(path + "/sheet.z", b);
        }
      }
    }
  }
} finally {
  await browser.close();
}
